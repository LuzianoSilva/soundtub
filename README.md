# SoundTub

Add-on acessível para baixar áudio MP3 e vídeo MP4 pelo NVDA. O atalho inicial é
`NVDA+Alt+Y`. Na janela principal, o botão **Configurações...** abre as
preferências do próprio SoundTub; não é necessário usar as configurações gerais
do NVDA.

Na janela, uma única lista reúne formato e qualidade: MP3 em 128, 192, 256
ou 320 kbps, ou MP4 com resolução máxima de 360p, 480p, 720p ou 1080p.
Use as setas para percorrer as opções. O MP3 é convertido para a taxa escolhida:
uma taxa maior não melhora a qualidade da fonte. Para MP4, é usada a melhor
resolução disponível até o limite escolhido; algumas fontes podem não oferecer
uma resolução dentro desse limite.

Ao chegar à lista com Tab, o primeiro item solicita que o usuário escolha o
formato e a qualidade. Nenhuma qualidade vem pré-selecionada; é necessário
usar as setas e escolher uma opção antes de iniciar o download.

O NVDA anuncia “Iniciando download” assim que o processo começa, junto com o
som `jogada_certa`, sem anunciar “Preparando download” nem “Analisando o
endereço”. Ao concluir com sucesso, ele anuncia o resultado e toca
`zona_cruzamento`.

## Configurações, atalho e idioma

Na janela principal, pressione Tab até **Configurações...**. A janela própria do
SoundTub permite exibir e alterar o atalho, restaurar `NVDA+Alt+Y` e escolher
Português (Brasil), English ou Español. A captura do atalho pode ser cancelada
com Escape e combinações já associadas a outro comando são recusadas quando o
NVDA consegue identificá-las.

As alterações são salvas de forma persistente, mas só entram em vigor depois de
reiniciar o NVDA. Ao salvar uma mudança, escolha entre reiniciar agora ou
**Não, vou reiniciar depois manualmente**. Enquanto a reinicialização for
adiada, o idioma e o atalho antigos continuam ativos, mesmo que a janela do
SoundTub seja fechada e reaberta. Cancelar a edição descarta as mudanças não
salvas; salvar sem alterações não solicita reinicialização.

Para baixar uma playlist, marque a opção correspondente e cole um endereço do
YouTube que contenha `list=`, como `youtube.com/playlist?list=...`. Endereços de
canal, como `youtube.com/@nome`, não identificam uma playlist e são recusados.
Se a playlist for interrompida, execute novamente o mesmo endereço, formato,
qualidade e pasta de destino. O SoundTub continuará arquivos parciais e ignorará
os itens já concluídos. O NVDA anuncia quando uma playlist está sendo retomada.
Depois que ela termina com sucesso, esse registro temporário é removido.

## Diferencial

O SoundTub foi projetado para uma experiência centrada no NVDA, sem depender da
acessibilidade de páginas ou aplicativos externos. A interface é totalmente operável
por teclado e o leitor de telas anuncia a análise do endereço, o início e o progresso
do download, a posição na playlist, conclusões parciais e erros. Em playlists, os
arquivos já concluídos são preservados e somente os itens ausentes são tentados
novamente, inclusive após fechar o NVDA ou reiniciar o computador. O funcionamento
é anônimo e não lê cookies nem contas do navegador.

## Arquitetura

- `gui.py`: janela wxPython, feedback acessível e coordenação da thread.
- `downloader.py`: processo isolado, progresso, cancelamento e tradução de erros.
- `config.py`: persistência da pasta, do formato, do atalho e do idioma.
- `settings.py`: configurações acessíveis dentro do SoundTub e diálogo de reinício.
- `i18n.py`: catálogo isolado de traduções em pt_BR, en e es, carregado na inicialização.
- `utils.py`: validação de URL, caminhos e mensagens amigáveis.
- `dependencies/win64`: ferramentas internas; nada é instalado no Windows do usuário.

## Desenvolvimento

Execute os testes com `python -m unittest discover -s tests`. O pacote final é criado por
`tools/build_addon.ps1`, depois que as dependências verificadas forem preparadas.

O download deve ser usado apenas para conteúdo que o usuário tenha direito de baixar.

## Dependências e licenças

O pacote usa versões fixas de yt-dlp, FFmpeg e QuickJS-NG e inclui hashes, licenças e os
fontes correspondentes exigidos pelas ferramentas GPL. Consulte
`addon/globalPlugins/soundtub/dependencies/THIRD-PARTY-NOTICES.txt`. O FFmpeg GPL
foi escolhido porque a conversão MP3 requer libmp3lame. A compilação compartilhada
evita duplicar as bibliotecas usadas por FFmpeg e FFprobe, preservando a instalação
em um único arquivo.

O SoundTub também inclui um provedor local de PO Token em Rust. Ele permite que o
yt-dlp responda às verificações anônimas do YouTube sem ler cookies, abrir navegador
ou acessar uma conta do usuário.
