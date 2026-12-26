import logging
import os
import subprocess
import threading
from hashlib import sha256
from pathlib import Path

from .utils import (
    friendly_error,
    has_permanent_content_error,
    parse_playlist_done,
    parse_playlist_done_path,
    parse_playlist_item,
    parse_progress,
    youtube_playlist_id,
)
from .i18n import tr as _

log = logging.getLogger("nvda.soundtub")

AUDIO_QUALITIES = (128, 192, 256, 320)
VIDEO_QUALITIES = (360, 480, 720, 1080)


class DownloadCancelled(Exception):
    pass


class DownloadWorker:
    def __init__(self, tools_dir, url, media_format, destination, playlist, on_progress, on_done, on_status=None, on_item=None, quality=None, state_dir=None, resume_allowed=True):
        self.tools_dir = Path(tools_dir)
        self.url = url
        self.media_format = media_format
        allowed = AUDIO_QUALITIES if media_format == "MP3" else VIDEO_QUALITIES if media_format == "MP4" else ()
        self.quality = int(quality if quality is not None else (192 if media_format == "MP3" else 1080))
        if self.quality not in allowed:
            raise ValueError("Qualidade ou formato inválido")
        self.destination = destination
        self.playlist = playlist
        self.on_progress = on_progress
        self.on_done = on_done
        self.on_status = on_status or (lambda message: None)
        self.on_item = on_item or (lambda index, total: None)
        self.state_dir = Path(state_dir) if state_dir else None
        self.resume_allowed = resume_allowed
        self._archive_path = self._playlist_state_path("archive")
        self._active_path = self._playlist_state_path("active")
        self._process = None
        self._cancelled = threading.Event()
        self._thread = None
        self._cancel_command_started = False

    def start(self):
        self._thread = threading.Thread(target=self._run, name="SoundTubDownload", daemon=True)
        self._thread.start()

    def cancel(self):
        self._cancelled.set()
        process = self._process
        if process and process.poll() is None:
            try:
                if os.name == "nt":
                    if not self._cancel_command_started:
                        self._cancel_command_started = True
                        threading.Thread(
                            target=self._terminate_windows_process,
                            args=(process.pid,),
                            name="SoundTubCancel",
                            daemon=True,
                        ).start()
                else:
                    process.terminate()
            except OSError:
                log.exception("Falha ao encerrar o processo do SoundTub")

    def _terminate_windows_process(self, process_id):
        try:
            subprocess.run(
                ["taskkill.exe", "/PID", str(process_id), "/T", "/F"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, timeout=5, check=False, shell=False,
            )
        except OSError:
            log.exception("Falha ao encerrar a árvore de processos do SoundTub")

    def _playlist_state_path(self, extension):
        playlist_id = youtube_playlist_id(self.url)
        if not self.playlist or not self.state_dir or not playlist_id:
            return None
        destination = str(Path(self.destination).resolve()).casefold()
        identity = "%s\0%s\0%d\0%s" % (
            playlist_id, self.media_format, self.quality, destination
        )
        name = sha256(identity.encode("utf-8")).hexdigest()
        return self.state_dir / (name + "." + extension)

    def _archive_count(self):
        if not self._archive_path or not self._archive_path.is_file():
            return 0
        try:
            entries = {
                line.strip()
                for line in self._archive_path.read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines()
                if line.strip()
            }
            return len(entries)
        except FileNotFoundError:
            return 0
        except OSError:
            log.exception("Não foi possível ler o histórico da playlist")
            return 0

    def _clear_playlist_state(self):
        for path in (self._archive_path, self._active_path):
            if not path:
                continue
            try:
                path.unlink(missing_ok=True)
            except OSError:
                log.exception("Não foi possível limpar o histórico %s", path)

    def _playlist_output_dir(self):
        if not self._active_path or not self._active_path.is_file():
            return None
        try:
            value = self._active_path.read_text(encoding="utf-8").strip()
        except OSError:
            log.exception("Não foi possível ler o diretório da playlist")
            return None
        return Path(value) if value else None

    def _prepare_download_start(self, resumed=False):
        if resumed:
            self.on_status(_(
                "Retomando playlist. Os itens já concluídos serão ignorados."
            ))
        self.on_status(_("O download iniciará em instantes..."))
        if self._cancelled.wait(1.0):
            raise DownloadCancelled()
        self.on_status(_("O download começará em 3, 2, 1..."))
        if self._cancelled.wait(3.0):
            raise DownloadCancelled()

    def build_command(self, player_client="visionos,web_embedded", playlist_items=None):
        ytdlp = self.tools_dir / "yt-dlp.exe"
        ffmpeg = self.tools_dir
        command = [
            str(ytdlp), "--newline", "--no-warnings",
            "--force-ipv4", "--continue", "--retries", "5", "--fragment-retries", "5",
            "--progress-template", "download:ST_PROGRESS:%(progress._percent_str)s",
            "--ffmpeg-location", str(ffmpeg),
            "--windows-filenames", "--trim-filenames", "180",
        ]
        if self.playlist:
            command.extend([
                "--yes-playlist",
                "--print", "before_dl:ST_ITEM:%(playlist_index)s:%(playlist_count)s",
                "--print", "after_move:ST_DONE:%(playlist_index)s:%(playlist_count)s:%(filepath)s",
                "-o", str(Path(self.destination) / "%(playlist_title).150B" / "%(playlist_index)03d - %(title).150B.%(ext)s"),
            ])
            if self._archive_path:
                command.extend(["--download-archive", str(self._archive_path)])
            if playlist_items:
                command.extend(["--playlist-items", ",".join(str(item) for item in playlist_items)])
        else:
            command.extend([
                "--no-playlist",
                "-o", str(Path(self.destination) / "%(title).180B.%(ext)s"),
            ])
        quickjs = self.tools_dir / "qjs.exe"
        if quickjs.is_file():
            command.extend(["--js-runtimes", "quickjs:%s" % quickjs])
        plugins = self.tools_dir / "plugins"
        command.extend(["--plugin-dirs", str(plugins)])
        if player_client == "mweb":
            provider = self.tools_dir / "bgutil-pot.exe"
            command.extend([
                "--extractor-args", "youtubepot-bgutilcli:cli_path=%s" % provider,
                "--extractor-args", "youtube:player_client=mweb",
            ])
        else:
            command.extend([
                "--extractor-args",
                "youtube:player_client=%s" % player_client,
            ])
        if self.media_format == "MP3":
            command.extend([
                "-f", "bestaudio/best", "-x", "--audio-format", "mp3",
                "--audio-quality", "%dK" % self.quality, "--embed-metadata",
            ])
        else:
            command.extend([
                "-f", "bv*[height<=%d]+ba/b[height<=%d]" % (self.quality, self.quality),
                "-S", "res:%d,vcodec:h264,acodec:aac" % self.quality,
                "--merge-output-format", "mp4", "--recode-video", "mp4",
                "--embed-metadata",
            ])
        command.extend(["--", self.url])
        return command

    def _run(self):
        output = []
        completed_items = set()
        playlist_total = None
        partial_failure = False
        resumed = False
        try:
            required = (
                "yt-dlp.exe", "ffmpeg.exe", "ffprobe.exe", "qjs.exe",
                "bgutil-pot.exe", "plugins/bgutil-ytdlp-pot-provider-rs.zip",
            )
            missing = [name for name in required if not (self.tools_dir / name).is_file()]
            if missing:
                raise RuntimeError(_("Ferramentas internas ausentes: %s") % ", ".join(missing))
            creationflags = 0
            if os.name == "nt":
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if self._active_path:
                self.state_dir.mkdir(parents=True, exist_ok=True)
                if not self.resume_allowed:
                    self._clear_playlist_state()
                else:
                    output_dir = self._playlist_output_dir()
                    resumed = bool(output_dir and output_dir.is_dir())
                    if not resumed:
                        self._clear_playlist_state()
                self._active_path.touch(exist_ok=True)
            retry_items = None
            for player_client in ("visionos,web_embedded", "mweb"):
                attempt_output = []
                self._prepare_download_start(resumed if player_client == "visionos,web_embedded" else False)
                log.info("Tentando download com o cliente anônimo %s", player_client)
                self._process = subprocess.Popen(
                    self.build_command(player_client, retry_items),
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                    creationflags=creationflags, shell=False,
                )
                for line in self._process.stdout:
                    clean = line.strip()
                    attempt_output.append(clean)
                    log.debug("yt-dlp: %s", clean)
                    playlist_item = parse_playlist_item(clean)
                    if playlist_item is not None:
                        item_index, item_total = playlist_item
                        if item_total:
                            playlist_total = item_total
                        self.on_item(item_index, item_total)
                    playlist_done = parse_playlist_done(clean)
                    if playlist_done is not None:
                        item_index, item_total = playlist_done
                        completed_items.add(item_index)
                        if item_total:
                            playlist_total = item_total
                        done_path = parse_playlist_done_path(clean)
                        if done_path and self._active_path:
                            self._active_path.write_text(
                                str(Path(done_path[2]).parent), encoding="utf-8"
                            )
                    progress = parse_progress(clean)
                    if progress is not None:
                        self.on_progress(progress)
                    if self._cancelled.is_set():
                        break
                return_code = self._process.wait()
                output.extend(attempt_output)
                if self._cancelled.is_set():
                    raise DownloadCancelled()
                if return_code == 0:
                    break
                if self.playlist and completed_items:
                    if has_permanent_content_error("\n".join(attempt_output)):
                        log.info(
                            "A playlist contém conteúdo indisponível; "
                            "não será feita uma tentativa de autorização."
                        )
                        partial_failure = True
                        break
                    if player_client == "visionos,web_embedded" and playlist_total:
                        retry_items = [
                            index for index in range(1, playlist_total + 1)
                            if index not in completed_items
                        ]
                        if retry_items:
                            log.warning(
                                "A primeira tentativa da playlist foi parcial; "
                                "tentando somente os itens ausentes: %s",
                                retry_items,
                            )
                            continue
                    partial_failure = True
                    break
                log.warning(
                    "Cliente %s falhou; tentando a alternativa anônima. Saída: %s",
                    player_client, " | ".join(attempt_output[-5:]),
                )
            else:
                raise RuntimeError("\n".join(output[-40:]))
        except DownloadCancelled:
            self.on_done(False, _("Download cancelado."))
        except Exception as error:
            log.exception("Erro no download do SoundTub")
            self.on_done(False, friendly_error(str(error)))
        else:
            completed_total = max(len(completed_items), self._archive_count())
            if self.playlist and playlist_total and completed_total < playlist_total:
                missing = playlist_total - completed_total
                message = _(
                    "Playlist concluída parcialmente: %(completed)d de %(total)d itens baixados. "
                    "%(missing)d item ou itens estavam indisponíveis ou foram recusados. "
                    "Os arquivos concluídos não foram repetidos."
                ) % {
                    "completed": completed_total,
                    "total": playlist_total,
                    "missing": missing,
                }
                self.on_done(False, message)
            elif partial_failure:
                self.on_done(False, _(
                    "A playlist foi concluída parcialmente. Os arquivos concluídos não foram repetidos."
                ))
            else:
                self._clear_playlist_state()
                self.on_done(True, _("Download concluído com sucesso."))
        finally:
            self._process = None
