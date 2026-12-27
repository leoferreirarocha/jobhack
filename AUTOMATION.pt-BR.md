# Motor de candidaturas do JobHack

Avaliação técnica do código anterior, decisões tomadas, uso, limites e o que ainda não foi verificado.

## Situação da verificação

| Item | Situação |
| --- | --- |
| Formulários do Greenhouse, Lever, Ashby, Workable, Gupy e um site próprio | Envio testado com páginas fictícias locais. **Nenhuma candidatura real foi enviada.** |
| Preenchimento em formulários reais | Conferido em vagas públicas do Greenhouse, Lever, Ashby e Workable, com perfil fictício. Toda gravação era respondida localmente e o motor parava antes do envio |
| Interpretação das perguntas | Medida em 133 vagas públicas do Greenhouse, de 45 empresas: 103 formulários completos sem ajuda, com um perfil fictício quase completo e modo Autônomo. Nos outros faltavam dados que só a pessoa tem ou a vaga só aceitava moradores de outro país |
| Login no Gupy | Página real reconhecida. Entrar com uma conta foi testado só na cópia local. O Gupy pode pedir uma verificação de robô, que é sua |
| Anexo do currículo pela extensão | Testado no Chromium com formulário fictício |
| Campanha de 4.200 vagas, com queda no meio | Testada com portal simulado: nenhuma candidatura repetida |
| Windows: executável, DPAPI, agenda, início com o Windows, instalador e atualização | Testados num Windows limpo do GitHub: testes do motor, agenda, aviso diário, instalação, abertura, troca de versão com o aplicativo aberto e remoção, com os dados preservados. Falta baixar uma atualização publicada de verdade, porque ainda não há release com o instalador |
| Assinatura do instalador | Preparada na publicação, **não executada**. Falta o certificado |
| Leitura do e-mail | Testada com caixa postal simulada. **Nenhuma caixa real foi lida** |
| Teste dos portais | Testado com páginas fictícias locais, inclusive com um formulário alterado |
| APIs oficiais (Greenhouse, Ashby, Workable) | Testadas com servidor simulado. Exigem chave emitida pela empresa |
| Piloto com candidaturas reais | **Pendente.** Depende da sua autorização, uma a uma |

Os portais mudam sem aviso. Quando o formulário não é reconhecido, a vaga fica bloqueada e nada é enviado. Depois de três falhas seguidas, só aquele portal é pausado.

## Avaliação do código anterior

| Pergunta | O que o código fazia | Consequência |
| --- | --- | --- |
| Como as vagas entram na fila | `service.search` filtra o índice local, `dispatch` monta a lista na memória a cada abertura | Sem estado por vaga, nada a retomar |
| E-mail ou portal | `delivery.recipient` procura uma instrução explícita de envio por e-mail. O resto é "portal" | Portais só abriam um link |
| Autorização | Plano salvo com `send` e uma cópia congelada do currículo e dos itens | Mantido para o e-mail |
| PDFs | `optimizer`, `skill_tail` e `onepage` geram, `archive` guarda com SHA-256 | Reaproveitado sem mudança |
| Anexo | Só na mensagem SMTP | Faltava anexar em formulário |
| Deduplicação | `sent`, `applied_once` e `signals.url_key` | Chave por vaga, sem o ID do portal |
| Registro | `sent` reserva antes do SMTP, `outcomes` guarda a etapa | A reserva inspirou o registro anterior ao clique |
| Task Scheduler | `--cycle` executa `service.cycle` e termina | Agora também continua a campanha |
| Extensão | Uma aba local pareada responde a ações de uma lista fechada | Mantido, com duas ações novas |
| Banco de respostas | Frases idênticas no navegador, por site e com validade | Sem interpretação, sem origem, sem reúso |

O que impedia o envio automático: não havia navegador controlado, estado por vaga, leitura de formulários nem respostas com origem. Os limites de 5 PDFs por lote, 100 vagas na lista e 50 envios por dia foram retirados ou elevados. O envio por e-mail do plano aceita até 500 por dia.

## Arquitetura

O motor fica em `jobpilot/apply/`. Ele usa os módulos existentes e não altera as tabelas antigas.

| Módulo | Responsabilidade |
| --- | --- |
| `store` | Tabelas `apply_*`, proteção de valores com DPAPI |
| `profile`, `tenure`, `evidence` | Perfil estruturado, importação do currículo, tempo de experiência com períodos sobrepostos contados uma vez |
| `questions`, `options` | Intenção, categoria A–F, escopo da pergunta e escolha entre as opções |
| `policy` | Autonomia, categorias, exceções, autorização e registro de alterações |
| `answers`, `composer`, `salary`, `bank` | Resposta com regra, origem e fatos usados. Textos por cargo e empresa. Banco aprovado |
| `queue` | Campanhas, estados, intervalos por site e plataforma, novas tentativas, duplicidade, estimativa |
| `logins` | Conta por portal, reconhecimento da página de login e entrada só no endereço daquele portal |
| `countries` | Países, cidades, estados e nacionalidades como os formulários escrevem |
| `tidy` | Limpeza dos currículos feitos em massa |
| `documents`, `mail` | PDF conferido antes do anexo, canal de e-mail |
| `forms`, `browser`, `adapters`, `attempt` | Leitura e preenchimento, perfil próprio do navegador, regras de cada portal, uma candidatura |
| `api` | APIs oficiais, só com credencial |
| `engine`, `center`, `report`, `portable`, `health` | Execução contínua, comandos da interface, comprovantes, backup, teste dos portais |

Um portal novo é uma linha em `ADAPTERS`. Uma pergunta nova é uma regra em `questions` e um método `on_*` em `answers`.

**Contratos que não devem ser quebrados**

1. `submitted_at` é gravado antes do clique de envio. Se o processo morrer depois disso, o resultado é **incerto** e nunca se repete sozinho.
2. Uma candidatura só é **confirmada** com página, mensagem ou resposta oficial do portal, ou com a sua verificação.
3. "Aceito pelo SMTP" não é entrega.
4. Texto de páginas externas é lido apenas como pergunta ou opção. Nunca muda regra, permissão ou perfil.
5. Categoria E (declarações legais e pessoais) nunca é deduzida. Só usa o que você salvou.
6. CAPTCHA, MFA e verificação de identidade param a tarefa e pedem a sua ação. As outras continuam. A senha só é digitada pelo motor quando você a salvou, e só na página de login daquele portal.
7. Só um processo executa a fila (`automation.lock`).

## Como usar

1. Em **Currículo**, salve o currículo principal.
2. Em **Perfil** (Application Profile Setup), confira o que foi importado. Preencha ao menos nome, e-mail, remuneração, disponibilidade e declarações legais. Se você tem uma deficiência, informe o tipo, qual categoria marcar quando o formulário não oferecer o seu tipo e se precisa de adaptação: os formulários perguntam nessa ordem. Marque **Não sei** ou **Não se aplica** quando for o caso.
3. Em **Perfil → Regras de resposta**, escolha o modo e autorize. Leia a parte sobre tempo mínimo de experiência.
4. Em **Perfil → Testar uma pergunta**, confira algumas respostas.
5. Em **Candidaturas → Contas dos portais**, salve a conta dos portais que exigem uma, como o Gupy.
6. Inicie uma campanha pequena e escolha o que acontece antes do envio. **Enviar sozinho** é o padrão nos modos Equilibrado e Autônomo. **Piloto** preenche até 50 formulários, alternando os portais, e espera a sua autorização em **Candidaturas → Pendências**, uma a uma ou todas de uma vez.
7. Com os primeiros resultados conferidos nos próprios portais, inicie uma campanha maior.

Num perfil novo, o **primeiro uso guiado** percorre currículo, perfil, regras e piloto em sequência. Dá para sair e voltar em **Candidaturas → Passo a passo**.

### Pendências

Tudo que espera por você fica numa lista só, do mais urgente ao menos urgente: entrevistas a confirmar, logins e verificações, candidaturas a autorizar, resultados incertos e perguntas.

A página de uma vaga pendente fica aberta. Se você completar o que faltava, o JobHack continua dali. Se você enviar, ele reconhece a confirmação e registra como enviada. O que você digitar vira resposta para as próximas. Fora da janela do JobHack, use **Já enviei**.

### Contas dos portais

- O JobHack usa uma janela própria do Chrome ou do Edge. Desde a versão 136, o Chrome não deixa nenhum programa controlar o perfil principal da pessoa. Por isso a janela não tem a sua conta do Google nem as suas extensões.
- O login feito nela é guardado, inclusive os que o navegador esqueceria ao fechar.
- Com a conta salva, ele entra de novo sozinho quando a sessão acaba. Senha recusada não é repetida.
- Um botão opcional, como "Candidatar-se com o LinkedIn", não conta como login.
- **Abrir vaga** usa o seu navegador de sempre, com a sua conta e o JobHack Fill.

### Limpeza dos currículos

No fim de uma rodada, os PDFs feitos para ela são apagados e o texto fica, então qualquer um pode ser refeito. A campanha também pode **apagar tudo** ou **manter os arquivos**. **Liberar espaço** faz o mesmo na hora. O comprovante, as respostas e o registro do envio ficam.

### Teste dos portais

Abre uma vaga de cada portal e confere se o formulário ainda é o que o JobHack conhece. Não preenche nem envia nada. Roda uma vez por semana junto do resumo, antes de uma campanha quando o último teste está velho, ou quando você pedir. Um portal que mudou aparece com aviso antes de a campanha começar.

### Respostas por e-mail e resumo diário

As duas opções são desligadas de fábrica e ficam em **Candidaturas → Resumo, e-mail e portais**.

- **Respostas no seu e-mail** entra por IMAP com uma senha de aplicativo, só para leitura: não marca, não responde e não apaga. Uma resposta clara muda a etapa da vaga e pode ser desfeita. Uma resposta duvidosa espera a sua confirmação. Outlook.com não aceita esse tipo de acesso.
- **Resumo diário** mostra um aviso do Windows no horário escolhido, com enviadas, pendentes e entrevistas.

### Tempo mínimo de experiência

Quando a empresa pede, por exemplo, "5 anos de Unity", há três regras:

- **Só o que as datas mostram** (padrão no modo Conservador). Responde com o tempo calculado.
- **O mínimo pedido, se a competência está no perfil** (padrão no Equilibrado).
- **O mínimo pedido, mesmo sem a competência no perfil** (padrão no Autônomo).

As duas últimas podem declarar mais experiência do que o seu currículo mostra. A declaração é sua, a empresa pode verificar e isso pode encerrar um processo seletivo ou um contrato. Cada resposta desse tipo aparece no comprovante como "não vem do seu histórico". A regra pode ser trocada sem mudar o modo.

A opção **Declara que as informações de cada candidatura são verdadeiras** vale para todas as respostas, inclusive essas.

### Velocidade

| Modo | Mesmo site | Mesma plataforma | Entre duas quaisquer |
| --- | ---: | ---: | ---: |
| Conservador | 180 s | 90 s | 45 s |
| Equilibrado | 90 s | 40 s | 15 s |
| Intensivo | 45 s | 20 s | 5 s |
| Personalizado | a partir de 15 s | a partir de 8 s | a partir de 2 s |

No Equilibrado, 4.200 vagas distribuídas em cinco plataformas levam no mínimo cerca de 18 horas só de intervalos, e mais quando uma plataforma concentra as vagas. O tempo real depende dos portais. Um aviso de excesso (HTTP 429) pausa só aquele site, pelo tempo que ele pedir.

### Vagas novas

**Continuar procurando** faz a campanha buscar de novo a cada 6 horas. Entram na fila só as vagas que combinam com os filtros do momento em que você autorizou, até o máximo de candidaturas definido. Mudar a busca na tela não muda a campanha. Quando não há mais nada a enviar, ela fica aberta e mostra a hora da próxima busca. **Parar de buscar vagas novas** encerra esse acompanhamento. A opção não vale para o piloto nem para uma lista escolhida à mão.

### Resposta diferente do currículo

Antes do envio, o motor compara as respostas com o texto do PDF que será anexado: e-mail, telefone, empresa e cargo atuais, formação, curso, instituição, conclusão, idiomas e tempo de experiência. Se algo não combinar, a vaga para e mostra os dois lados. Você confirma as respostas ou corrige o perfil ou o currículo e devolve a vaga à fila. Uma competência que só não aparece no PDF não conta como diferença. O tempo mínimo declarado por uma regra que você autorizou também não, porque já vem marcado no comprovante.

### Execução longa

- A campanha continua com a janela do JobHack fechada, enquanto o computador estiver ligado e a sessão do Windows aberta.
- Depois de reiniciar, ela continua quando o JobHack abre. **Abrir com o Windows** faz isso no login, sem abrir a janela.
- Uma busca recorrente em **Agenda e e-mail** também continua a campanha pelo Task Scheduler.

### Quanto o JobHack responde sozinho

| Situação | Conservador | Equilibrado | Autônomo |
| --- | --- | --- | --- |
| Fato do perfil ou do currículo, com outras palavras ou opções | Responde | Responde | Responde |
| Continuação, como "se sim, qual?" | Responde se o perfil disser | Igual | Igual |
| Pergunta aberta nova | Espera | Espera | Escreve com a sua experiência mais próxima |
| Preferência não informada | Espera | Espera | Aceita o que a vaga pede, menos mudança de endereço |
| Conhecimento sem registro no perfil | Espera | "Não" ou o nível mais baixo | Igual, menos o tempo mínimo pedido, que segue a regra acima |
| Pergunta demográfica sem resposta | Espera | Espera | "Prefiro não responder", quando existe |
| Declaração legal ou pessoal | Só o que você salvou | Igual | Igual |

O comprovante marca o que foi estimado.

## JobHack Fill

A extensão continua sem botão de envio e sem acesso permanente a sites. Novidades:

- **Responder com meu perfil do JobHack** envia as perguntas do formulário aberto ao aplicativo local e mostra cada resposta com a origem. Respostas protegidas ou que não vêm do seu histórico ficam desmarcadas.
- **Anexar meu currículo (PDF)** usa o arquivo preparado para a vaga, se ela estiver na fila. Se não estiver, prepara um pela sua rotina salva. O site pode receber o arquivo assim que ele é anexado. Outros arquivos, como fotos e certificados, continuam com você.
- O painel mostra a plataforma e a situação da vaga na fila. **Eu enviei esta candidatura** registra um envio feito por você.
- **Sempre ler este site** pede a permissão de um único site e pode ser desfeito no mesmo botão.

## Dados e privacidade

- Tudo fica em `%LOCALAPPDATA%\JobHackPreview021`. O login dos portais fica na pasta `browser`, que só o JobHack usa, e uma cópia protegida da sessão.
- Declarações legais e pessoais, chaves de API, sessões e senhas do e-mail e dos portais são protegidas pela sua conta do Windows.
- O registro guarda o tipo da falha, nunca o conteúdo digitado. Capturas de tela são opcionais e mascaram os campos.
- O backup leva perfil, respostas aprovadas e regras. Não leva declarações protegidas, sessões, senhas nem autorizações. Depois de restaurar, autorize as regras de novo.
- **Apagar dados locais** remove também perfil, banco, campanhas, arquivos e o navegador do JobHack.

## Dependências e custo

A única dependência nova é o [Playwright](https://playwright.dev/python/) (Apache 2.0, gratuito). Ele controla o Chrome ou o Edge já instalado, então nada precisa ser baixado além do aplicativo. Nenhuma chave, assinatura ou serviço pago é necessário, e não há uso de modelo de linguagem: as respostas são montadas por regras locais.

## Limites conhecidos

- **LinkedIn, Indeed e Glassdoor** não são automatizados. As vagas deles ficam como inelegíveis para o motor.
- **Lever e Gupy** usam só o navegador.
- Textos são montados com trechos do seu perfil. Eles são corretos e específicos, mas mais simples do que um texto escrito por você. Preencha **Perguntas abertas** para melhorar.
- Perguntas em idiomas além de português e inglês aguardam revisão.
- A estimativa de tempo é larga no começo e se ajusta depois das primeiras candidaturas.
- Cada portal tem termos de uso próprios. Alguns restringem automação. Verifique antes de uma campanha grande.
- O executável cresce, porque inclui o componente do Playwright.
