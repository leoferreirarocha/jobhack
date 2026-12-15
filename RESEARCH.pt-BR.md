# JobPilot Local • evidências e decisões de produto

Edição piloto de 15 de dezembro de 2026. Revisão dirigida de pesquisas, documentação de plataformas, autoridades públicas e imprensa. Os estudos abaixo têm populações, países e desfechos diferentes. Nenhum deles testou este aplicativo. A prioridade do produto é aumentar conversas úteis e entrevistas por hora investida, com controle sobre a divulgação do currículo.

## O que sustenta cada decisão

### 1. Ajudar a encontrar cargos que a pessoa não buscaria pelo nome

Em experimento com pessoas desempregadas em Edimburgo, Belot, Kircher e Muller ofereceram sugestões de ocupações para ampliar buscas. O benefício variou com o comportamento inicial. Quem já procurava de forma abrangente teve pouco a ganhar. O estudo motiva uma sugestão opcional, em especial para buscas estreitas. A adequação ao mercado brasileiro exige validação local. [Review of Economic Studies, 2019](https://academic.oup.com/restud/article/86/4/1411/5115940) · [Síntese do Banco Mundial](https://blogs.worldbank.org/en/impactevaluations/are-jobseekers-looking-too-narrowly-jobs)

O JobPilot mostra famílias ocupacionais com pelo menos dois termos em comum quando o campo de cargo está vazio. O usuário escolhe qual explorar. A contagem da sugestão considera essa correspondência mínima. Ao clicar, a busca mostra a família inteira dentro dos demais filtros, inclusive anúncios que mencionam outras tecnologias. Cargos, localidades e pisos de uma rotina só mudam quando ela é salva novamente.

### 2. Melhorar o texto respeitando a experiência real

Um experimento de campo com quase meio milhão de participantes de um mercado de trabalho on-line encontrou 8% mais contratações no grupo com assistência de escrita. O resultado é relativo, naquele contexto. Não mede o efeito de repetir termos, de atingir uma porcentagem de correspondência ou de enviar uma grande quantidade de inscrições. [Working paper NBER 30886](https://www.nber.org/papers/w30886) · [Cobertura reunida pelo MIT](https://news.mit.edu/news-clip/forbes-674)

O editor destaca vocabulário presente nas duas fontes e ordena listas dentro de cada experiência. A versão para a área usa frequência por documento, evitando que uma empresa domine a análise repetindo uma expressão no mesmo anúncio. Empresas que publicam muitas vagas ainda pesam mais. Termos da descrição institucional também contam. A próxima melhoria é separar requisitos obrigatórios, diferenciais, benefícios e apresentação da empresa e mostrar o trecho de origem de cada termo.

O Greenhouse documenta erros de leitura com construções como tabelas complexas, elementos gráficos e informações de contato fora do corpo. O PDF usa texto selecionável em uma coluna e títulos simples. A extração de volta confirma legibilidade no leitor testado, sem garantia de aprovação em sistemas de terceiros. [Greenhouse Support](https://support.greenhouse.io/hc/en-us/articles/200989175-Unsuccessful-resume-parse)

### 3. Tornar o primeiro contato pertinente

Experimentos de grande escala sobre recomendações de conexão no LinkedIn encontraram uma relação não linear entre força dos vínculos e mobilidade profissional. A utilidade variou com o setor. Isso justifica explorar conexões profissionais além do círculo imediato. O estudo não testou disparos frios em massa. [Rajkumar e colaboradores, Science, 2022](https://pubmed.ncbi.nlm.nih.gov/36107999/) · [Stanford Report](https://news.stanford.edu/stories/2022/09/real-strength-weak-ties)

A página da vaga tenta localizar canais profissionais publicados no próprio texto. Uma busca manual por equipe de recrutamento e uma mensagem editável complementam esses canais. Antes de escrever, verifique a responsabilidade da pessoa e acrescente uma evidência concreta de trabalho. O aplicativo não adivinha endereços privados ou dispara mensagens diretas em redes sociais.

### 4. Acompanhar resultados e recuperar a rotina

Uma meta-análise de 47 intervenções experimentais ou quase experimentais associou melhores resultados à combinação de desenvolvimento de habilidades, apresentação, definição de metas e componentes motivacionais. A razão de chances agregada não pode ser aplicada diretamente a um usuário do aplicativo. [Liu, Huang e Wang, Psychological Bulletin, 2014](https://pubmed.ncbi.nlm.nih.gov/24588365/)

A agenda e as etapas dão continuidade à busca. O relatório permite separar volume lido, filtro, elegibilidade de envio, transmissão e retorno. A data de acompanhamento serve para ordenação. A proposta de avaliação é comparar, por quatro semanas, respostas positivas por candidatura, entrevistas por dez horas de busca, tempo até o primeiro retorno, candidaturas fora do escopo e contatos duplicados. Registrar separadamente respostas automáticas. Usar o mesmo prazo de observação por vaga. Os dados ficam com o candidato.

### 5. Automatizar o que cada canal permite

O Greenhouse disponibiliza leitura pública dos anúncios e exige autenticação para envio por API. A Lever exige uma chave concedida pela empresa para candidaturas programáticas. O LinkedIn restringe automações de terceiros. No Brasil, o Portal Emprega Brasil permite ao trabalhador registrar preferências e consultar oportunidades. A leitura de páginas públicas não concede acesso às contas dos usuários. [Greenhouse](https://docs.greenhouse.io/job-board) · [Lever](https://github.com/lever/postings-api) · [LinkedIn](https://www.linkedin.com/help/linkedin/answer/a1341543) · [Ministério do Trabalho e Emprego](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/sistema-nacional-de-emprego-sine/portal-emprega-brasil)

O aplicativo consulta APIs públicas e envia por SMTP apenas dentro de regras explícitas. A cota depende também do provedor de e-mail. Os repositórios comunitários usam a API pública do GitHub, sujeita a limites por origem das requisições. O programa mantém o último resultado de uma fonte que falhou e bloqueia o uso desse resultado para envio. [Limites da API pública](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)

A imprensa relata mudanças em processos seletivos diante da disseminação de textos gerados por IA. É contexto para desenho do produto. As taxas de resposta da pessoa valem mais para decidir sua estratégia do que metas de volume retiradas dessas reportagens. [The Guardian, julho de 2025](https://www.theguardian.com/technology/2025/jul/13/graduates-teach-first-in-person-interviews-ai) · [SHRM, Talent Trends 2025](https://www.shrm.org/topics-tools/research/2025-talent-trends)

### 6. Proteger candidato e destinatário

Domínios autorizados, acesso local, validação de URL, simulação, controle de frequência e reserva de envio reduzem riscos. Uma comunidade aberta pode conter anúncios falsos. A FTC descreve golpes em que pessoas pagam para desbloquear tarefas. O JobPilot bloqueia algumas expressões de cobrança na rotina, mas não verifica identidade ou reputação do anunciante. [FTC, 2025](https://consumer.ftc.gov/consumer-alerts/2025/08/how-spot-avoid-task-scams)

O Windows guarda a credencial SMTP com DPAPI vinculada ao usuário. A agenda usa o Agendador de Tarefas, com execução interativa sob a sessão conectada. [Microsoft DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) · [Agendador do Windows](https://learn.microsoft.com/pt-br/windows-server/administration/windows-commands/schtasks-create)

## Arquitetura atual

| Módulo | Responsabilidade | Ponto de extensão |
| --- | --- | --- |
| jobpilot/sources.py | Leitura pública e normalização | Novo adaptador que devolve anúncios com identificador estável, título, empresa, descrição, link, data, local e modalidade |
| jobpilot/matching.py | Filtros, termos, classificação, contatos e frequência | Vocabulários por profissão, testes de localização e remuneração |
| jobpilot/documents.py | Extração de texto e reconstrução de PDF | Formatos adicionais, modelos por idioma e evidências revisadas |
| jobpilot/delivery.py | Agenda, credencial, regras de canal e SMTP | Integrações autorizadas por empregador, confirmação e recibos |
| jobpilot/service.py | SQLite, filtros salvos, reserva e relatórios | Repositório transacional e fila durável em uma versão para equipes |
| app.py e public | API em loopback, sessão temporária e interface | Novos painéis sem acoplar as fontes de vagas ao navegador |

O aplicativo local foi desenhado para uma pessoa por conta Windows. Leitura paralela limitada, bloqueio de ciclos concorrentes, transações e chaves únicas atendem a esse cenário. A base de dados local e o servidor de interface não devem ser expostos à internet. O saldo de envios usa a data local e inclui tentativas reservadas. Uma interrupção depois da reserva requer conferência manual.

## Próximo produto • empresas procurando profissionais

A melhor expansão começa com empresas publicando suas vagas em um formato aberto, com requisitos estruturados, salários, região, validade e canal de recebimento verificado. O computador do profissional pode continuar comparando essas vagas com o perfil local sem transmitir dados à central.

1. **Canal oficial de entrada.** Verificar domínio da empresa, responsável e autorização do ATS. Emitir um identificador por vaga e uma chave de idempotência por candidatura. Devolver um recibo verificável. Medir a parcela de vagas com canal oficial e priorizar parceiros que concedam acesso a envio.
2. **Visibilidade opcional.** O candidato escolhe publicar um perfil reduzido, com funções, projetos que selecionou, competências e disponibilidade. Definir validade e empresas bloqueadas. Exigir permissão separada para revelar nome, contato e currículo completo. Não importar silenciosamente o SQLite de ninguém.
3. **Convites reversos.** A empresa envia um convite com salário, responsabilidade, regime e razão do interesse. A pessoa decide se libera uma conversa. Limitar convites repetidos, admitir denúncia e bloqueio. Dar preferência a exemplos de trabalho e critérios ligados ao cargo.
4. **Serviço multiempresa.** Separar organizações, autenticação, papéis, armazenamento de documentos, permissões, trilhas de auditoria e exclusão. Usar banco transacional com isolamento por organização, trabalhadores de fila e processamento idempotente. Tratar a busca textual como índice reconstruível. Sem dados de contato no índice.
5. **Governança antes do lançamento.** Mapear finalidade e hipótese legal por fluxo, limitar retenção, atender acesso, correção, revogação e revisão de decisões automatizadas. Excluir atributos sensíveis da classificação e testar vieses por setor e região. A LGPD e as orientações da ANPD exigem análise do caso concreto, inclusive para dados publicados. [LGPD, especialmente arts. 6º, 7º, 11, 18 e 20](https://planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) · [Guia da ANPD](https://www.gov.br/anpd/pt-br/assuntos/noticias/anpd-lanca-guia-orientativo-sobre-legitimo-interesse)

## Critérios para o próximo piloto

Testar com currículos e anúncios voluntários de pelo menos três setores. Antes de liberar um novo canal, testar cópias de anúncios, remuneração por hora ou anual, regiões ambíguas, desatualização, resposta perdida, recusa do servidor e retomada do computador. Para cada falso positivo, guardar um exemplo anonimizado de regressão. Acompanhar a proporção de candidaturas qualificadas que viram entrevista e quantas pessoas revogam a visibilidade do perfil. Usar resultados do piloto para calibrar limites e decidir se vale introduzir um modelo semântico local opcional.
