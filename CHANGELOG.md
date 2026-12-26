# Histórico de mudanças

## 4.3.1

- Corrige a retomada de playlists para só reutilizar o histórico quando a pasta
  real da playlist ainda existir.
- Substitui o aviso de autorização anônima por mensagens de início e pela
  contagem regressiva “O download começará em 3, 2, 1...”.
- Permite fechar o SoundTub normalmente depois que o usuário cancela um
  download em andamento.

## 4.3.0

- Adiciona o botão **Configurações...** à janela principal do SoundTub, sem criar
  categoria nas configurações gerais do NVDA.
- Permite personalizar ou restaurar o atalho e escolher Português (Brasil),
  English ou Español.
- Exibe o atalho atualmente configurado e anuncia claramente o atalho anterior
  e o novo após uma alteração.
- Mantém as configurações ativas separadas das salvas: idioma e atalho só mudam
  após reiniciar o NVDA, com opção de adiar a reinicialização.
- Centraliza as traduções da interface, das mensagens faladas e dos erros nos
  três idiomas disponíveis.
- Usa um campo de texto acessível para digitar o atalho no formato
  `NVDA+Alt+T`, confirmar com Enter e manter a leitura das letras e do símbolo
  `+` pelo NVDA.

## 4.2.0

- Atualiza o yt-dlp para 2026.12.12, corrigindo mudanças recentes no acesso do
  YouTube que podiam impedir downloads.
- Usa os clientes `visionos` e `web_embedded` antes da tentativa anônima com
  `mweb`, mantendo o fluxo sem cookies nem login.
- Adiciona a categoria SoundTub nas configurações do NVDA, com campo para o
  usuário escolher e alterar o atalho de abertura.
- Melhora as mensagens para formatos indisponíveis e restrições de idade.

## 4.1.1

- Ao marcar o download de playlist, aceita somente um endereço do YouTube com
  identificador `list=` e informa claramente quando foi colado um link de canal.
- Retoma automaticamente playlists interrompidas usando o mesmo formato e a
  mesma qualidade, preserva arquivos parciais e ignora os itens já concluídos.
- O NVDA anuncia quando uma playlist está sendo retomada.

## 4.1.0

- Reúne formato e qualidade em uma única lista acessível por setas: MP3 em
  128, 192, 256 ou 320 kbps e MP4 com resolução máxima de 360p, 480p, 720p ou 1080p.
- A lista começa com um convite para selecionar formato e qualidade, sem
  pré-selecionar 192 kbps ou qualquer outra opção.
- Mantém a qualidade escolhida para todos os itens de uma playlist e nas tentativas de recuperação.
- Reproduz jogada_certa ao iniciar o processo e zona_cruzamento na
  conclusão bem-sucedida, sem substituir as mensagens faladas do NVDA.
- Remove o anúncio redundante “Preparando download”; o NVDA anuncia
  “Iniciando download” imediatamente no começo, junto com o som, sem anunciar
  “Analisando o endereço” nem repetir o aviso de início. Mantém fala e som na conclusão.

## 4.0.0

- Adota numeração superior à versão 3.3.3 que chegou a ser publicada durante a
  preparação para a Loja de Complementos do NVDA.
- Altera o atalho padrão de NVDA+Alt+C para NVDA+Alt+Y para evitar conflito com o
  comando de comentários e notas usado em alguns aplicativos.
- Explica com mais clareza o fluxo de trabalho acessível e integrado ao NVDA.

## 3.3.3 — versão anterior ao envio à loja

- Oferece uma interface acessível para baixar áudio MP3 e vídeo MP4.
- Permite baixar vídeos individuais e playlists completas em pastas organizadas.
- Anuncia as etapas de preparação, o item atual e o resultado do download pelo NVDA.
- Usa download anônimo, sem cookies do navegador, com alternativa local de PO Token.
- Evita identificadores desnecessários nos nomes dos arquivos.
- Trata itens privados, removidos ou indisponíveis e informa resultados parciais.
- Inclui ajuda em português e inglês, licença GPL-3.0-or-later e dependências verificadas.
- Declara compatibilidade até o NVDA 2026.1.
