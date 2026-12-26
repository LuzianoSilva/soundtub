import importlib.util
import builtins
import sys
import tempfile
import types
import unittest
import wave
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "addon" / "globalPlugins" / "soundtub"
builtins._ = lambda text: text

soundtub_package = types.ModuleType("soundtub")
soundtub_package.__path__ = [str(PACKAGE)]
sys.modules["soundtub"] = soundtub_package


class _FakeSection(dict):
    def __missing__(self, key):
        defaults = {
            "downloadFolder": "",
            "defaultFormat": "MP3",
            "shortcut": "kb:NVDA+alt+y",
            "language": "pt_BR",
        }
        value = defaults[key]
        self[key] = value
        return value


class _FakeConf:
    def __init__(self):
        self.spec = {}
        self.sections = {}
        self.save_count = 0

    def __getitem__(self, key):
        return self.sections.setdefault(key, _FakeSection())

    def save(self):
        self.save_count += 1


fake_config = types.ModuleType("config")
fake_config.conf = _FakeConf()
sys.modules["config"] = fake_config


def load(name):
    spec = importlib.util.spec_from_file_location(
        name, PACKAGE / (name.rsplit(".", 1)[-1] + ".py")
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


i18n = load("soundtub.i18n")
soundtub_config = load("soundtub.config")
utils = load("soundtub.utils")
downloader = load("soundtub.downloader")


class CoreTests(unittest.TestCase):
    def test_shortcut_and_language_persistence(self):
        self.assertEqual(soundtub_config.get_shortcut(), "kb:NVDA+alt+y")
        self.assertEqual(soundtub_config.set_shortcut("NVDA+Alt+T"), "kb:NVDA+alt+t")
        self.assertEqual(soundtub_config.get_shortcut(), "kb:NVDA+alt+t")
        self.assertEqual(soundtub_config.set_language("en"), "en")
        self.assertEqual(soundtub_config.get_language(), "en")
        self.assertEqual(soundtub_config.set_language("invalid"), "pt_BR")
        self.assertEqual(soundtub_config.get_language(), "pt_BR")

    def test_url_validation(self):
        self.assertEqual(
            utils.validate_url(" https://example.com/v?id=1 "),
            "https://example.com/v?id=1",
        )
        self.assertIsNone(utils.validate_url("javascript:alert(1)"))
        self.assertIsNone(utils.validate_url("https://user:secret@example.com"))

    def test_youtube_playlist_url_validation(self):
        self.assertTrue(utils.is_youtube_playlist_url(
            "https://www.youtube.com/playlist?list=PL123"
        ))
        self.assertTrue(utils.is_youtube_playlist_url(
            "https://www.youtube.com/watch?v=abc&list=PL123"
        ))
        self.assertTrue(utils.is_youtube_playlist_url(
            "https://youtu.be/abc?list=PL123"
        ))
        self.assertFalse(utils.is_youtube_playlist_url(
            "https://www.youtube.com/@PlaylistMakr"
        ))
        self.assertFalse(utils.is_youtube_playlist_url(
            "https://youtube.com.evil.example/playlist?list=PL123"
        ))
        self.assertEqual(
            utils.youtube_playlist_id(
                "https://www.youtube.com/watch?v=abc&list=PL123"
            ),
            "PL123",
        )

    def test_progress(self):
        self.assertEqual(utils.parse_progress("ST_PROGRESS: 25.7%"), 25)
        self.assertEqual(utils.parse_progress("x ST_PROGRESS:100%"), 100)
        self.assertIsNone(utils.parse_progress("download started"))

    def test_playlist_item(self):
        self.assertEqual(utils.parse_playlist_item("ST_ITEM:3:12"), (3, 12))
        self.assertEqual(utils.parse_playlist_item("ST_ITEM:1:NA"), (1, None))
        self.assertIsNone(utils.parse_playlist_item("other output"))
        self.assertEqual(utils.parse_playlist_done("ST_DONE:15:16"), (15, 16))
        self.assertEqual(utils.parse_playlist_done("ST_DONE:2:NA"), (2, None))
        self.assertIsNone(utils.parse_playlist_done("ST_ITEM:2:16"))

    def test_playlist_command(self):
        worker = downloader.DownloadWorker(
            ROOT, "https://example.com/list", "MP3", ROOT, True,
            lambda value: None, lambda success, message: None,
        )
        command = worker.build_command()
        self.assertIn("--yes-playlist", command)
        self.assertNotIn("--no-playlist", command)
        self.assertTrue(any("%(playlist_title)" in value for value in command))
        self.assertTrue(any("ST_DONE" in value for value in command))

    def test_youtube_command_uses_resilient_clients(self):
        worker = downloader.DownloadWorker(
            ROOT, "https://example.com/video", "MP3", ROOT, False,
            lambda value: None, lambda success, message: None,
        )
        command = worker.build_command()
        self.assertIn(
            "youtube:player_client=visionos,web_embedded",
            command,
        )

    def test_playlist_retry_only_missing_items(self):
        worker = downloader.DownloadWorker(
            ROOT, "https://example.com/list", "MP3", ROOT, True,
            lambda value: None, lambda success, message: None,
        )
        command = worker.build_command("mweb", [4, 9])
        position = command.index("--playlist-items")
        self.assertEqual(command[position + 1], "4,9")

    def test_playlist_command_enables_resume_and_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            worker = downloader.DownloadWorker(
                ROOT,
                "https://www.youtube.com/playlist?list=PL123",
                "MP3",
                ROOT,
                True,
                lambda value: None,
                lambda success, message: None,
                quality=192,
                state_dir=folder,
            )
            command = worker.build_command()
            self.assertIn("--continue", command)
            self.assertNotIn("--no-continue", command)
            archive_position = command.index("--download-archive")
            self.assertEqual(
                Path(command[archive_position + 1]), worker._archive_path
            )

            other_quality = downloader.DownloadWorker(
                ROOT,
                "https://www.youtube.com/playlist?list=PL123",
                "MP3",
                ROOT,
                True,
                lambda value: None,
                lambda success, message: None,
                quality=320,
                state_dir=folder,
            )
            self.assertNotEqual(worker._archive_path, other_quality._archive_path)

            other_destination = downloader.DownloadWorker(
                ROOT,
                "https://www.youtube.com/playlist?list=PL123",
                "MP3",
                Path(folder) / "other",
                True,
                lambda value: None,
                lambda success, message: None,
                quality=192,
                state_dir=folder,
            )
            self.assertNotEqual(worker._archive_path, other_destination._archive_path)

    def test_playlist_resume_requires_previous_output_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "downloads"
            destination.mkdir()
            worker = downloader.DownloadWorker(
                ROOT,
                "https://www.youtube.com/playlist?list=PL123",
                "MP3",
                destination,
                True,
                lambda value: None,
                lambda success, message: None,
                quality=192,
                state_dir=folder,
            )
            worker.state_dir.mkdir(parents=True, exist_ok=True)
            worker._active_path.write_text(str(destination / "Playlist"), encoding="utf-8")
            self.assertFalse(worker._playlist_output_dir().is_dir())
            worker._clear_playlist_state()
            self.assertFalse(worker._active_path.exists())

    def test_playlist_state_records_output_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "downloads"
            output = destination / "Playlist"
            output.mkdir(parents=True)
            worker = downloader.DownloadWorker(
                ROOT,
                "https://www.youtube.com/playlist?list=PL123",
                "MP3",
                destination,
                True,
                lambda value: None,
                lambda success, message: None,
                quality=192,
                state_dir=folder,
            )
            worker.state_dir.mkdir(parents=True, exist_ok=True)
            worker._active_path.write_text(str(output), encoding="utf-8")
            self.assertEqual(worker._playlist_output_dir(), output)

    def test_interrupted_playlist_is_announced_as_resume(self):
        events = []
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "downloads"
            output = destination / "Playlist"
            output.mkdir(parents=True)
            worker = downloader.DownloadWorker(
                ROOT,
                "https://www.youtube.com/playlist?list=PL123",
                "MP3",
                destination,
                True,
                lambda value: None,
                lambda success, message: events.append(("done", success)),
                lambda message: events.append(("status", message)),
                quality=192,
                state_dir=folder,
            )
            worker.state_dir.mkdir(parents=True, exist_ok=True)
            worker._active_path.write_text(str(output), encoding="utf-8")
            process = mock.Mock()
            process.stdout = ["ST_ITEM:1:1", "ST_DONE:1:1"]
            process.wait.return_value = 0
            with mock.patch.object(Path, "is_file", return_value=True), mock.patch.object(
                downloader.subprocess, "Popen", return_value=process,
            ), mock.patch.object(worker._cancelled, "wait", return_value=False):
                worker._run()
            self.assertFalse(worker._active_path.exists())
        self.assertEqual(
            events[0],
            ("status", "Retomando playlist. Os itens já concluídos serão ignorados."),
        )
        self.assertEqual(events[-1], ("done", True))

    def test_audio_quality_presets(self):
        for quality in downloader.AUDIO_QUALITIES:
            worker = downloader.DownloadWorker(
                ROOT, "https://example.com/video", "MP3", ROOT, False,
                lambda value: None, lambda success, message: None, quality=quality,
            )
            command = worker.build_command()
            self.assertEqual(command[command.index("--audio-quality") + 1], "%dK" % quality)

    def test_video_quality_caps_resolution(self):
        for quality in downloader.VIDEO_QUALITIES:
            worker = downloader.DownloadWorker(
                ROOT, "https://example.com/video", "MP4", ROOT, False,
                lambda value: None, lambda success, message: None, quality=quality,
            )
            command = worker.build_command()
            self.assertEqual(command[command.index("-f") + 1],
                             "bv*[height<=%d]+ba/b[height<=%d]" % (quality, quality))
            self.assertIn("res:%d,vcodec:h264,acodec:aac" % quality, command)

    def test_start_is_announced_once_before_progress(self):
        events = []
        worker = downloader.DownloadWorker(
            ROOT, "https://example.com/video", "MP3", ROOT, False,
            lambda value: events.append(("progress", value)),
            lambda success, message: events.append(("done", success)),
            lambda message: events.append(("status", message)),
        )
        process = mock.Mock()
        process.stdout = ["ST_PROGRESS:10%", "ST_PROGRESS:50%"]
        process.wait.return_value = 0
        with mock.patch.object(Path, "is_file", return_value=True), mock.patch.object(
            downloader.subprocess, "Popen", return_value=process,
        ), mock.patch.object(worker._cancelled, "wait", return_value=False):
            worker._run()
        self.assertEqual(events[0], ("status", "O download iniciará em instantes..."))
        self.assertEqual([event for event in events if event[0] == "status"],
                         [
                             ("status", "O download iniciará em instantes..."),
                             ("status", "O download começará em 3, 2, 1..."),
                         ])
        self.assertEqual(events[-1], ("done", True))

    def test_rejects_unsupported_quality(self):
        with self.assertRaises(ValueError):
            downloader.DownloadWorker(
                ROOT, "https://example.com/video", "MP4", ROOT, False,
                lambda value: None, lambda success, message: None, quality=2160,
            )

    def test_notification_sounds_are_valid_wave_files(self):
        for name in ("jogada_certa.wav", "zona_cruzamento.wav"):
            with wave.open(str(PACKAGE / "sounds" / name), "rb") as sound:
                self.assertGreater(sound.getnframes(), 0)
                self.assertEqual(sound.getsampwidth(), 2)

    def test_permanent_playlist_errors_do_not_need_authorization(self):
        self.assertTrue(utils.has_permanent_content_error("ERROR: Video unavailable"))
        self.assertTrue(utils.has_permanent_content_error("ERROR: Private video"))
        self.assertFalse(utils.has_permanent_content_error("HTTP Error 403: Forbidden"))

    def test_destination(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(Path(utils.ensure_destination(folder)), Path(folder).resolve())

    def test_friendly_errors(self):
        self.assertIn("não é compatível", utils.friendly_error("ERROR: Unsupported URL"))
        self.assertNotIn("ERROR", utils.friendly_error("ERROR: something internal"))
        self.assertIn("limitou temporariamente", utils.friendly_error("HTTP Error 429: Too Many Requests"))
        self.assertIn("recusou", utils.friendly_error("HTTP Error 403: Forbidden"))
        self.assertIn("verificação anônima", utils.friendly_error("PO Token failed"))
        self.assertIn("acesso anônimo", utils.friendly_error("Sign in to confirm you're not a bot"))

    def test_playlist_done_path(self):
        self.assertEqual(
            utils.parse_playlist_done_path("ST_DONE:3:12:C:\\Downloads\\Playlist\\003 - item.mp3"),
            (3, 12, "C:\\Downloads\\Playlist\\003 - item.mp3"),
        )


if __name__ == "__main__":
    unittest.main()
