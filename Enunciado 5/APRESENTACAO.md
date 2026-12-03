# Lab05 — Roteiro da apresentação

**App:** <https://experimentacao-lab05-gerenciadores.streamlit.app> · **Artigo:** [RELATORIO.pdf](RELATORIO.pdf)
**Formato:** três falas corridas em **~10 min**. Ordem sugerida (combinar no grupo): Bernardo abre com o software e
como medimos, Luísa apresenta a pergunta, o método e o que o desenho permite afirmar, e Pedro fecha com os
resultados e o impacto. O professor pode perguntar qualquer parte a qualquer um.

**Antes de começar:** app aberto na aba **Todos × npm**, tela cheia, artigo aberto em outra aba.

---

# Parte 1 — As falas

## Bernardo · o software e como medimos (~3 min) · issue #122

> Todo projeto JavaScript começa do mesmo jeito: alguém roda `npm install`. O **gerenciador de pacotes** é o
> programa que baixa e monta as dependências, e ele roda em toda máquina de desenvolvedor e em **todo job de CI**.
>
> É software **real, em operação e de alto impacto**. O Node.js é a tecnologia web mais usada do mundo, por
> **48,7%** dos desenvolvedores no Stack Overflow Survey 2025, e o npm aparece em **56,8%**, atrás só do Docker.
> Comparamos **seis tratamentos**: o npm, que é o controle, o pnpm, o Bun e três modos do Yarn. Cinco deles tiveram
> release nas últimas oito semanas. O Yarn Classic está em manutenção desde 2024 e, mesmo assim, é o segundo mais
> usado.
>
> *(mostrar a tabela de variáveis ou a aba Método)* Medimos no **Windows 11**, em **três máquinas**, uma de cada
> integrante, e cada máquina é um **bloco**. Para não sujar o Windows de ninguém, montamos um **ambiente portátil**:
> Node e todos os gerenciadores numa pasta só, com versões fixadas e conferidas por hash, e nada instalado no
> sistema. E, para tirar a internet de casa da medição, todo mundo instalou de um **registry local**, o Verdaccio,
> com o **mesmo conjunto de pacotes nas três máquinas**. Resultado: a árvore instalada saiu **idêntica** nas 72
> células.
>
> Cada máquina rodou **6 gerenciadores × 4 cenários × 3 projetos × 10 repetições**, com o 10 vindo de uma análise
> de poder sobre o piloto, e a ordem sorteada a cada repetição. Foram **2.166 instalações, sem nenhuma falha**, de 4 a
> 5 horas e meia por máquina. Um validador junta tudo, confere o desenho e congela os dados com um hash. **Nenhuma
> medição foi apagada**: os picos ficam e são registrados.
>
> Duas coisas que o próprio estudo ensinou. No piloto, o **pnpm ignorou em silêncio** a nossa configuração e não
> usou o cache isolado; então o coletor passou a perguntar a cada gerenciador onde fica o cache e de onde ele baixa,
> e **aborta se algo estiver errado**. E, para checar se o registry local distorcia o resultado, rodamos uma rodada
> contra o **registry público**: o **ranking não mudou**, mas, no cenário a frio, o Verdaccio era um gargalo, então
> lá a vantagem de quem baixa em paralelo está **subestimada**.
>
> Por fim, o que veio dos labs anteriores: do **Lab01**, a coleta por API e o Kanban; do **Lab02**, o desenho com
> tratamentos, sorteio e repetição; do **Lab03**, o lead time do DORA, que usamos para traduzir o impacto; e do
> **Lab04**, a escolha do teste, a simulação de poder, o bootstrap e o dashboard publicado. Novo neste lab: o registry
> local, a medição de CPU, memória e disco e o confronto com as promessas dos fabricantes.
>
> A Luísa mostra agora como isso virou pergunta, hipótese e o que dá para afirmar.

## Luísa · pergunta, método, 7 categorias, ameaças e adoção (~3 min) · issue #123

> A pergunta é simples de dizer: **quanto tempo e quanto disco cada gerenciador gasta para instalar projetos Node
> reais no Windows, em cada cenário?** E mais duas: **as promessas dos fabricantes se confirmam?** E **a adoção
> acompanha o desempenho?** Isso virou quatro perguntas, formalizadas pelo **GQM**: RQ1, todos contra o npm; RQ2,
> as três variantes do Yarn entre si; RQ3, promessa contra realidade; RQ4, adoção contra desempenho.
>
> As hipóteses são **bicaudais, alfa de 5%, e sobre a mediana** — porque tempo de instalação é assimétrico, tem
> cauda à direita, e média aqui engana. Por isso a análise é **não paramétrica**: **Wilcoxon pareado** com
> correção de **Holm** na RQ1, **Friedman** com post-hoc na RQ2. E, junto de todo p-valor, duas coisas que
> importam mais que ele: o **delta de Cliff**, que é tamanho de efeito, e o **speedup com intervalo de confiança
> por bootstrap**. Porque na reinstalação uma diferença de décimos de segundo pode ser significativa sem ser
> relevante — e é exatamente o caso.
>
> *(mostrar a tabela das 7 categorias, no artigo)* Classificando a pesquisa: **aplicada**, porque entrega uma
> recomendação para uma decisão concreta; **explicativa quanto ao efeito**, já que manipulamos a causa, mas
> **descritiva quanto ao mecanismo**, porque o *por quê* veio de inspeção depois, não do desenho;
> **quantitativa**; **experimental** no caminho 1 e **documental** no caminho 2; **transversal** no experimento e
> **longitudinal** na série de downloads; de **controle alto, com três desvios registrados**, não escondidos; e de
> **evidência alta dentro do escopo, mas no nível da máquina**.
>
> Essa última é a **ameaça principal**. As 10 repetições de uma máquina **não são 10 amostras de "máquinas
> Windows"** — isso é **pseudorreplicação**. No nível que permitiria generalizar, **n é 3**, e com três medianas
> nenhum teste chega a p menor que 0,25. Então os p-valores valem para **estas três máquinas**. O que dá confiança
> é outra coisa: das **51 comparações significativas, 48 têm o mesmo sentido nas três máquinas**, com efeitos
> grandes. Isso é **consistência, não generalização**. Nas outras ameaças: o Defender ficou ligado **de
> propósito**, porque é o que todo mundo usa, e isso é metade do resultado; CPU e memória não sustentam conclusão
> sobre o Bun; e isto é Windows, registry local e **nenhum monorepo** — justo onde o pnpm anuncia o maior ganho.
>
> Na **RQ4**, coletamos **21.680 dias-pacote** de downloads do registry, de 2015 a 2026. O pnpm é o mais rápido
> entre os não-npm **e** o mais baixado, **+404%** no último ano; o Bun é o que mais cresce, **+691%**; o Yarn
> Classic, o pior em CI, é o que menos cresce, **+50%**. Os dois sinais apontam para o mesmo lado — **e o estudo
> para aí, de propósito**. São cinco pontos, e **download não é uso**: o npm tem **6,2%** dos downloads e é o mais
> usado do mundo, com 56,8%, porque já vem com o Node. A RQ4 **descreve, não explica**.
>
> O Pedro mostra agora os números.

## Pedro · resultados, promessas dos fabricantes e impacto (~3,5 min) · issue #124

*(a escrever pelo Pedro)*

---

# Parte 2 — Perguntas que podem cair no bloco do Bernardo

| Pergunta | Resposta curta |
|---|---|
| Por que esse software é de alto impacto? | Node.js é a tecnologia web mais usada (48,7% no Stack Overflow 2025) e o npm aparece em 56,8%. A instalação roda em toda máquina e em todo job de CI. |
| Por que um registry local? | Tira a velocidade da internet de cada casa da medição e evita carga repetida no registry público. A rodada contra o público manteve o ranking (#116). |
| Como garantiram o mesmo ambiente nas 3 máquinas? | Ambiente portátil com versões fixadas e conferidas por hash; mesmo armazenamento do Verdaccio (publicado com SHA-256); o coletor aborta se versão, cache ou registry divergirem. |
| Por que 10 repetições? | Análise de poder por simulação sobre o piloto, no estilo do Lab04 (`docs/poder.md`). |
| O que é "a frio" para vocês? | Sem cache do gerenciador e sem lockfile. O cache de arquivos do Windows não é apagado, então não é "máquina recém-ligada" (ameaça I2). |
| Houve falhas ou dados removidos? | Nenhuma falha nas 2.166 instalações e nenhuma linha removida. Os 11 picos (10 do npm) ficam nos dados e estão em `docs/validacao.md`. |
| CPU e memória são confiáveis? | São secundárias: amostragem a cada 50 ms subestima processos curtos, sobretudo o Bun (ameaça Co1). O tempo de relógio e o disco não são afetados. |
| O registry local muda o resultado? | O ranking não. No cenário a frio, o público foi mais rápido para 5 dos 6, e a vantagem do pnpm sobre o npm subiu de 2,6× para 4,5×: lá os ganhos estão subestimados. |

| Números para lembrar | |
|---|---|
| Desenho | 6 gerenciadores × 4 cenários × 3 projetos × 10 repetições, 3 máquinas (blocos) |
| Coleta | 2.166 instalações (2.160 medidas), 0 falhas, 23 a 25/11/2026 |
| Impacto do software | Node.js 48,7% · npm 56,8% (Stack Overflow 2025) |
| Registry público (#116) | 36 instalações, ranking idêntico; no frio, pnpm 2,6× → 4,5× sobre o npm |

---

# Parte 3 — Perguntas que podem cair no bloco da Luísa

| Pergunta | Resposta curta |
|---|---|
| Por que teste não paramétrico? | Tempo de instalação é assimétrico, com cauda à direita; a mediana é a medida honesta. Wilcoxon pareado na RQ1 e Friedman na RQ2, os dois sobre medianas. |
| Por que Wilcoxon **pareado**, e qual é o par? | Cada par é a mesma máquina, o mesmo projeto, o mesmo cenário e a mesma repetição, mudando só o gerenciador. Pareado remove a variação de hardware, que é grande. |
| Por que corrigir com Holm? | São 5 comparações contra o controle por célula; sem correção, a chance de um falso positivo passa de 20%. Holm é uniformemente mais potente que Bonferroni e não exige independência. |
| Por que 5 comparações e não 15 pares? | Porque a RQ1 é "todos contra o controle", não "todos contra todos". Isso reduz a penalidade da correção múltipla sem perder a pergunta. |
| Por que relatam tamanho de efeito além do p? | Porque p responde "existe diferença", não "a diferença importa". Na reinstalação, 0,29 s de diferença é significativa e irrelevante. O delta de Cliff e o speedup com IC dizem o tamanho. |
| O que é pseudorreplicação, e por que admitem? | Tratar 10 repetições da mesma máquina como 10 amostras independentes de "máquinas Windows". Elas compartilham hardware, disco e configuração. Admitimos porque é verdade: no nível que generalizaria, n = 3. |
| Então os p-valores não valem? | Valem para **estas três máquinas**, que é o que medimos. Para generalizar faltam máquinas, não estatística. A consistência (48 de 51 com o mesmo sentido nos 3 blocos) é o que dá confiança. |
| Por que não testaram no nível da máquina? | Testamos o que daria: com 3 medianas por tratamento, um Wilcoxon bicaudal não desce de p = 0,25. Reportar isso seria teatro estatístico. |
| Por que deixaram o Defender ligado? | É a configuração de praticamente todo desenvolvedor Windows. Desligar mediria um ambiente que quase ninguém usa. O custo por arquivo criado é parte do resultado, não um defeito. |
| Por que a RQ4 não tem teste de hipótese? | n = 5, e as duas variantes do Berry dividem o mesmo pacote — então são 4 valores de adoção. Qualquer correlação aí seria ruído com cara de resultado. |
| Download não é uso: por que então coletar? | Porque é o único dado de operação público e longitudinal que existe para essas ferramentas. Ele descreve tendência e crescimento. Comparar o **nível** do npm com os outros é que é proibido. |
| O que é `tool_era`? | Três nomes (`bun`, `pnpm`, `yarn`) já existiam no registry antes das ferramentas. 24,1% de todo o download histórico do nome `bun` é de **outro pacote**, de 2013. A coluna marca os dias válidos. |
| Qual é a diferença entre os dois caminhos? | O experimento mede causa com controle, numa amostra minúscula do mundo. A série cobre o mundo e doze anos, mas é observacional. Nenhum dos dois responde sozinho à RQ4. |
| A classificação da pesquisa mudou depois de executar? | Nenhuma categoria foi reclassificada — o desenho declarado foi o executado. O que mudou foram três ressalvas: mecanismo descritivo, três desvios de controle e evidência no nível da máquina. |

| Números para lembrar (bloco da Luísa) | |
|---|---|
| Hipóteses | Bicaudais, α = 0,05, sobre a mediana, por cenário |
| Testes | Wilcoxon pareado + Holm (RQ1), Friedman + post-hoc (RQ2), δ de Cliff e speedup com IC 95% por bootstrap |
| RQ1 | 51 de 60 comparações rejeitam H₀; 39 a favor do desafiante, **12 a favor do npm** |
| Consistência | 48 das 51 com o mesmo sentido nas 3 máquinas; 32 significativas em cada máquina isolada |
| Pseudorreplicação | n = 3 no nível que generalizaria; com 3 medianas, p não desce de 0,25 |
| Série de downloads | 21.680 dias-pacote, 10/01/2015 a 23/11/2026, coletados em 24/11/2026 |
| RQ4 | pnpm +404% · Bun +691% · Yarn Classic +50% · npm com 6,2% da fatia e 56,8% de uso |
| Era da ferramenta | 24,1% do download histórico do nome `bun` é de outro pacote (2013) |
