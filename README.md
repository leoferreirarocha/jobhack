# JobPilot Local • edição piloto para Windows x64

Uma pessoa configura sua busca e o programa compara anúncios públicos com o currículo no próprio computador. Baixe **JobPilot-Windows-x64.zip** na seção **Releases** do repositório. O pacote inclui o executável e o manual. A primeira execução começa com a região Brasil, dez fontes, sem currículo, sem agenda e com os envios desligados. A busca requer internet. A edição e a consulta dos dados salvos funcionam offline. O aplicativo dispensa assinatura, cadastro no JobPilot, GPU e chave de IA.

![Painel do JobPilot com dados de demonstração](preview.png)

## Começar

1. Extraia o ZIP para uma pasta permanente e abra **JobPilot.exe**. A interface abre no navegador padrão em 127.0.0.1, uma conexão interna ao PC. Aguarde a primeira atualização. A versão piloto não tem assinatura digital de distribuidor.
2. Em **Currículo**, importe PDF com texto selecionável, DOCX ou TXT UTF-8 de até 6 MB, ou cole o conteúdo. O limite do PDF é 20 páginas. Confira nome, contato, títulos e ordem das seções. Salve e verifique o PDF exportado. O sistema reconstrói o documento em uma coluna a partir do texto. Colunas, links, ícones, tabelas e cabeçalhos do arquivo original podem perder informação.
3. Em **Explorar vagas**, deixe o cargo em branco para ver áreas sugeridas a partir de pelo menos dois termos em comum. Para restringir, separe títulos por vírgula. Um dos títulos deve ocorrer no anúncio. Por exemplo, use `Desenvolvedor, Desenvolvedora, Developer, Software Engineer, QA`. Para outra área, tente `Recepcionista, Atendimento, Customer Support`. Abra **Filtros** para excluir títulos, exigir termos, definir pisos CLT e PJ e escolher modalidade, contrato e nível. Clique em **Buscar**.
4. Para combinar uma cidade com trabalho remoto nacional, escreva, por exemplo, `Campinas`, deixe desmarcada a restrição local de remotas e marque Remoto, Híbrido e Presencial. Confira sempre os detalhes territoriais. Selecione **Pleno** para restringir ao nível identificado ou deixe todos os níveis livres para ter mais opções. Use **Excluir do título** para remover estágio e aprendiz.
5. Clique em uma vaga para comparar menções, ler o original, ver contatos publicados, preparar uma abordagem e adaptar o currículo. O editor permite corrigir o rascunho e baixar PDF ou TXT. Em **Mercado**, selecione primeiro um conjunto de cargos na busca e prepare uma versão que ressalte os termos recorrentes presentes no seu CV.
6. Em **Minhas vagas**, use o marcador para registrar etapa, data de retorno e notas. A data ordena sua lista de acompanhamento. Para um anúncio de outro portal, use **Colar anúncio** em **Fontes de vagas**. O anúncio fica salvo para análise manual.
7. **Encerrar** fecha o servidor da interface. Uma aba fechada sem encerrar pode deixar o processo ativo por cerca de 15 minutos. Abra novamente pelo executável.

## Configurar a rotina

Em **Piloto automático**, selecione execução manual, diária, semanal ou a cada 1 a 23 horas. O horário é o do Windows. Salve a rotina. Os filtros gravados são uma cópia da última busca salva. Explorar outros cargos não muda a rotina até salvá-la outra vez. A lista de fontes é compartilhada. O PC deve estar ligado, com o usuário conectado. A tarefa do Agendador do Windows funciona com a interface fechada. Se mover o executável, salve a rotina de novo.

- **Atualizar vagas** só consulta anúncios. **Simular rotina salva** mostra o que passaria pelos filtros sem transmitir o currículo. Veja o resultado e a prévia no relatório. Um anúncio pode mudar entre duas consultas.
- Para e-mail, use uma conta que permita SMTP com TLS implícito na porta 465. Informe o servidor, o remetente e uma senha de aplicativo do provedor. Nunca digite a senha principal. Adicione apenas domínios que verificou, por exemplo `empresa.com.br`. A correspondência é exata. Não adicione provedores de e-mail compartilhados com desconhecidos.
- Defina cobertura mínima de termos e limite por dia (1 a 50). São necessários currículo, cargo e região. Salve com as duas confirmações de envio marcadas para permitir envio nas execuções agendadas ou ao usar **Executar rotina salva**. Sem as confirmações, apenas a busca e o relatório ficam disponíveis. Alterar o currículo desliga novos envios até nova autorização.
- O envio usa o texto-base reconstruído em PDF. A opção de personalização automática prioriza itens nas listas de experiências usando o vocabulário da vaga. A versão mais ampla com novo objetivo e destaques é editável por vaga ou por área. Revise os textos.
- O programa procura uma instrução explícita de envio de CV por e-mail com destinatário único. Bloqueia casos ambíguos detectados, solicitações de assuntos específicos, dados adicionais, dados de remuneração duvidosos, anúncios de fonte com falha ou inseridos à mão, além de vagas com menos de dois termos em comum. Confira as regras antes de autorizar. A classificação depende de padrões textuais e pode errar.
- O histórico registra a tentativa antes do envio. Uma falha posterior reserva a vaga para verificação pessoal. Confira sua caixa de saída e o relatório. O mesmo ID ou combinação de empresa, título e destinatário fica bloqueado. Essa regra também pode bloquear uma republicação legítima.
- Em **Relatórios**, veja as últimas 50 execuções, resultados, falhas por fonte e links. Exporte CSV se quiser manter uma série maior. “Aceito pelo servidor” informa aceite pelo SMTP de saída. Entrega, leitura e contratação dependem de terceiros. A prévia usa a configuração atual e precisa que a vaga ainda esteja disponível no computador.
- Para desligar, escolha **Somente manual**, desmarque o envio e salve. Faça isso antes de remover o programa. **Privacidade** permite apagar também o banco lógico, inclusive a proteção contra duplicatas.

## Cobertura e limites

O catálogo inicial consulta seis painéis de empresas no Greenhouse e Lever e até 50 issues abertas de cada uma de quatro comunidades públicas de tecnologia no GitHub. Não exige plugin, conta ou token. São fontes mutáveis. A disponibilidade de vagas e contatos varia. Um nome de comunidade pode aparecer no lugar da empresa quando ela não está identificada no título. Para ampliar o catálogo, informe o identificador de outra empresa nos portais suportados. Não há acesso à conta do LinkedIn, a bases privadas nem envio por formulários de terceiros.

Os pisos são aplicados sobre valores em reais identificados como salário. Quando o regime é incerto, o maior piso prevalece. O usuário pode excluir salário ausente. A localização, senioridade e presença de benefícios são heurísticas. Cidades sem indicação de país, abreviaturas e moedas podem exigir revisão. A cobertura é a fração de termos reconhecidos no anúncio também mencionados no currículo. A ordenação reduz o peso de amostras muito curtas, dividindo acertos pelo número de termos mais quatro. Desempates usam data e salário. “Termos extras” amplia o dicionário. Um termo pode aparecer em uma negação, numa descrição institucional ou em requisito opcional.

O perfil, currículo em texto, notas, relatórios e anúncios ficam em `%LOCALAPPDATA%\JobPilotLocal`. A senha SMTP usa DPAPI do Windows. O restante do banco SQLite depende da proteção da conta local. Downloads ficam onde o navegador os salvar. Há um perfil por usuário do Windows. Para distribuir, compartilhe o ZIP limpo da versão. Evite compartilhar o banco.

## Reproduzir a partir do código

No Windows x64 com Python 3.14, execute na raiz do código descompactado.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

Para compilar, execute `.\build.ps1 -Python .\.venv\Scripts\python.exe`. O executável sai em dist. O modo agendado usa o argumento `--cycle`. Consulte [Pesquisa e arquitetura](PESQUISA.md) e [avisos de terceiros](AVISOS.txt).
