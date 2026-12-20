# Roteiro de testes manuais — SoundTub 4.3.0

Esses testes precisam ser executados no NVDA pelo responsável pela validação.
Não foram declarados como concluídos neste ambiente.

1. Instalar o pacote em uma instalação limpa e confirmar o atalho padrão `NVDA+Alt+Y`.
2. Atualizar uma instalação anterior e confirmar que pasta, downloads, playlists,
   qualidades, sons e o atalho existente continuam funcionando.
3. Abrir a janela principal e navegar somente com Tab/Shift+Tab; confirmar a
   sequência Escolher pasta, Baixar, Configurações..., Fechar (e o Cancelar
   existente durante um download).
4. Abrir Configurações..., verificar título, rótulos, foco e os botões Salvar e
   Cancelar. Confirmar que o foco volta a Configurações... ao fechar.
5. Capturar um novo atalho, cancelar com Escape, testar uma combinação inválida,
   testar um conflito conhecido e restaurar o padrão. Se a captura física não
   for reconhecida, digitar `NVDA+Alt+T` no campo e confirmar com Enter.
6. Salvar sem alterações e cancelar a janela; em ambos os casos não deve aparecer
   a pergunta de reinicialização.
7. Alterar somente o idioma para Português (Brasil), English e Español, salvar e
   conferir que todos os textos e mensagens do SoundTub mudam somente depois de
   reiniciar o NVDA.
8. Alterar somente o atalho; escolher “Não, vou reiniciar depois manualmente” e
   confirmar que o idioma e o atalho antigos continuam ativos, que o novo atalho
   não abre o SoundTub e que fechar/reabrir a janela não aplica a alteração.
9. Alterar idioma e atalho simultaneamente, escolher “Sim, quero reiniciar” e
   confirmar que o reinício oficial ocorre, o novo idioma é carregado, o novo
   atalho funciona e o antigo deixa de funcionar.
10. Repetir alterações antes de reiniciar e confirmar que os valores salvos mais
    recentes são os usados na próxima inicialização.
11. Verificar downloads individuais, playlists, retomada, escolha de MP3/MP4 e
    qualidade, progresso, cancelamento, `jogada_certa` no início e
    `zona_cruzamento` ao concluir.
12. Confirmar que a atualização não adicionou categoria ou item às configurações
    gerais do NVDA e que nenhuma conta/cookie do navegador é solicitado.
