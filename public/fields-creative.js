registerProfession("art", {
  name: ["Art & visual design", "Arte e design visual"],
  roles:
    "artist, artista, illustrator, ilustrador, ilustradora, designer, animator, animador, animadora, illustration",
  hints:
    "illustration, photoshop, ilustração, tipografia, desenho, identidade visual",
  units: [
    {
      title: ["Composition", "Composição"],
      caseA: [
        "Readers miss the headline of a crowded poster.",
        "Leitores não percebem o título de um cartaz cheio.",
      ],
      caseB: [
        "The main character disappears in a busy scene.",
        "O personagem principal some na cena carregada.",
      ],
      answer: [
        "Test silhouette and contrast at thumbnail size.",
        "Confira a silhueta e o contraste em miniatura.",
      ],
      b: [
        "Add fine textures to the most important shapes.",
        "Adicione texturas finas às formas mais importantes.",
      ],
      c: [
        "Increase detail and saturation across the artwork.",
        "Aumente detalhes e saturação em toda a arte.",
      ],
      why: [
        "Small previews expose weak visual hierarchy.",
        "Miniaturas revelam problemas de hierarquia visual.",
      ],
      d: [
        "Fine detail is the main cue at small scale.",
        "Detalhes finos guiam a leitura em escala reduzida.",
      ],
      e: [
        "Equal emphasis makes the focal point stand out.",
        "Ênfase igual destaca o ponto focal.",
      ],
    },
    {
      title: ["Art direction", "Direção de arte"],
      caseA: [
        "A client calls a first concept too cold.",
        "Um cliente acha o primeiro conceito frio demais.",
      ],
      caseB: [
        "Two reviewers disagree on what a playful style means.",
        "Dois revisores discordam sobre o que é um estilo lúdico.",
      ],
      answer: [
        "Agree on a set of annotated references first.",
        "Combine referências e anote o que funciona em cada uma.",
      ],
      b: [
        "Finish two polished pieces before requesting input.",
        "Finalize duas peças antes de pedir nova avaliação.",
      ],
      c: [
        "Adopt the palette used in the latest campaign.",
        "Adote a paleta usada na campanha mais recente.",
      ],
      why: [
        "Shared references make subjective goals concrete.",
        "Referências comuns tornam objetivos subjetivos concretos.",
      ],
      d: [
        "A polished finish settles stylistic disagreements.",
        "Um acabamento refinado resolve as divergências sobre estilo.",
      ],
      e: [
        "A palette alone defines the emotional brief.",
        "A paleta sozinha define o tom da peça.",
      ],
    },
    {
      title: ["Production", "Produção"],
      caseA: [
        "An illustration loses detail on its final printed surface.",
        "A ilustração perde detalhes no material impresso.",
      ],
      caseB: [
        "A logo breaks down on small embroidered patches.",
        "O logo perde definição em pequenos bordados.",
      ],
      answer: [
        "Proof a simplified version on the actual medium.",
        "Teste uma versão mais simples no suporte de uso real.",
      ],
      b: [
        "Evaluate a higher resolution monitor preview.",
        "Avalie a prévia em um monitor de maior resolução.",
      ],
      c: [
        "Check the artwork on a full-size office print.",
        "Confira a arte em impressão comum de tamanho grande.",
      ],
      why: [
        "The final material and scale set practical limits.",
        "Material e escala finais impõem limites práticos.",
      ],
      d: [
        "Monitor detail predicts every material accurately.",
        "A imagem no monitor prevê o resultado em cada material.",
      ],
      e: [
        "Extra pixels prevent loss on textured surfaces.",
        "Mais pixels evitam perdas em toda textura.",
      ],
    },
  ],
});

registerProfession("media", {
  name: ["Marketing & communications", "Marketing e comunicação"],
  roles:
    "marketing, social media, jornalista, journalist, editor, redator, copywriter, comunicação, writer, content",
  hints: "SEO, campanhas, jornalismo, copywriting, redação",
  units: [
    {
      title: ["Editorial review", "Revisão editorial"],
      caseA: [
        "A viral claim cites an unknown survey.",
        "Uma frase viral cita uma pesquisa desconhecida.",
      ],
      caseB: [
        "A release quotes an unusually large percentage.",
        "Um comunicado cita um percentual muito alto.",
      ],
      answer: [
        "Locate the original study and check its base.",
        "Localize o estudo original e confira a base.",
      ],
      b: [
        "Count the outlets that repeated the number.",
        "Conte os veículos que repetiram o número.",
      ],
      c: [
        "Ask which version of the claim reads best.",
        "Pergunte qual versão do dado soa melhor.",
      ],
      why: [
        "The original denominator changes how a statistic reads.",
        "A base original muda a interpretação da estatística.",
      ],
      d: [
        "Multiple mentions validate the original estimate.",
        "O número de menções confirma a validade do dado original.",
      ],
      e: [
        "The largest percentage best reflects scale.",
        "O maior percentual reflete melhor a escala.",
      ],
    },
    {
      title: ["Campaigns", "Campanhas"],
      caseA: [
        "Clicks grow but signups stay flat.",
        "Os cliques crescem, mas os cadastros estagnam.",
      ],
      caseB: [
        "A new ad generates traffic with fewer purchases.",
        "Um anúncio gera tráfego com menos compras.",
      ],
      answer: [
        "Trace the path from each ad to completion.",
        "Rastreie o caminho de cada anúncio até a conclusão.",
      ],
      b: [
        "Reallocate spend to the ad with most clicks.",
        "Realoque a verba ao anúncio com mais cliques.",
      ],
      c: [
        "Expand impressions across the existing audience.",
        "Amplie as impressões dentro do público atual.",
      ],
      why: [
        "Clicks measure attention earlier than the desired action.",
        "Cliques medem atenção antes da ação desejada.",
      ],
      d: [
        "More clicks guarantee more completed sales.",
        "Mais cliques garantem mais vendas concluídas.",
      ],
      e: [
        "Impressions identify where visitors abandon.",
        "Impressões identificam onde há abandono.",
      ],
    },
    {
      title: ["Experiments", "Experimentos"],
      caseA: [
        "Two subject lines need a fair comparison.",
        "Dois assuntos de e-mail precisam de comparação justa.",
      ],
      caseB: [
        "The team wants to isolate a headline effect.",
        "A equipe quer isolar o efeito de um título.",
      ],
      answer: [
        "Randomly split the same audience at one time.",
        "Divida o mesmo público ao acaso no mesmo horário.",
      ],
      b: [
        "Use different channels for each headline.",
        "Use canais diferentes para cada título.",
      ],
      c: [
        "Send one version to the most active readers.",
        "Envie uma versão aos leitores mais ativos.",
      ],
      why: [
        "Comparable groups help isolate a single change.",
        "Grupos comparáveis ajudam a isolar uma mudança.",
      ],
      d: [
        "Different audience profiles isolate a headline effect.",
        "Públicos diferentes isolam o efeito de cada título.",
      ],
      e: [
        "The most engaged readers represent all users.",
        "Leitores ativos representam todos os usuários.",
      ],
    },
  ],
});
