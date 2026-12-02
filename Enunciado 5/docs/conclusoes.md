# Conclusões e limitações (T21, #118)

Fecha o estudo respondendo às duas perguntas do enunciado: **o que o estudo mostrou** (§1) e **o
que isso significa para quem usa** (§2). As limitações que cercam cada afirmação estão na §3, e o
que fica para depois, na §4.

Base: `data/processed/runs_all.csv`, **2.160 instalações medidas** em 3 máquinas Windows 11, entre
23 e 25/11/2026, mais **21.680 dias-pacote** de downloads do registry (10/01/2015 a 23/11/2026,
coletados em 24/11/2026). Desenho completo e congelado, conferido em
[`validacao.md`](validacao.md); ameaças em [`ameacas.md`](ameacas.md); categorias revisadas em
[`proposta.md` §8](proposta.md).

> **Toda afirmação aqui vale para estas 3 máquinas, estes 3 projetos e um registry local.** Não é
> uma frase de protocolo: é a consequência direta da pseudorreplicação (§3.1). Onde o texto diz
> "mais rápido", leia "mais rápido nestas condições".

---

## 1. O que o estudo mostrou

### 1.1 Não existe um gerenciador mais rápido

O resultado mais robusto é também o que mais contraria a forma como a pergunta costuma ser feita.
Das 12 células (3 projetos × 4 cenários), **o vencedor é o pnpm em 6, o Bun em 3 e o Yarn Berry
PnP em 3**. Nenhum gerenciador vence em todas, e o npm não vence em nenhuma.

O cenário manda mais que o gerenciador. Somando as três instalações de uma volta completa de CI:

| Gerenciador | Volta de CI (soma das 3 medianas) | Contra o npm |
|---|---:|---:|
| Yarn Berry PnP | 17,6 s | **−42 %** |
| pnpm | 20,0 s | **−34 %** |
| Bun | 26,5 s | −13 % |
| npm (controle) | 30,4 s | — |
| Yarn Berry node-modules | 37,0 s | +22 % |
| Yarn Classic | 48,4 s | **+59 %** |

Mas o mesmo Yarn Classic que é o pior em CI é **o mais rápido nas três reinstalações** (0,23 s nos
três projetos). E o mesmo Yarn Berry PnP que lidera o CI fica **atrás do npm** na reinstalação
(0,92×). Quem escolhe por um número único escolhe pelo cenário errado.

Das 60 comparações contra o npm (5 gerenciadores × 12 células), **51 rejeitaram H₀** com Wilcoxon
pareado e correção de Holm. Dessas, 39 são a favor do desafiante e **12 são a favor do npm**: o
controle não é um saco de pancadas.

| Gerenciador | Células mais rápido | Células mais lento | Speedup (média geométrica) | Amplitude |
|---|---:|---:|---:|---|
| pnpm | 12 | 0 | **2,94×** | 1,35× a 10,52× |
| Bun | 9 | 2 | 2,35× | 0,36× a 28,43× |
| Yarn Classic | 7 | 3 | 1,41× | 0,26× a 4,52× |
| Yarn Berry PnP | 7 | 3 | 1,39× | 0,47× a 12,11× |
| Yarn Berry node-modules | 4 | 4 | 0,86× | 0,42× a 1,38× |

O **pnpm é o único que nunca perde para o npm** em nenhuma das 12 células. É o resultado mais
próximo de uma recomendação geral que o estudo produz — e ainda assim ele não é o mais rápido em
metade delas.

### 1.2 As promessas dos fabricantes não se confirmam no Windows

De **24 comparações** entre o speedup anunciado e o IC 95 % do medido (2 fabricantes × 3 projetos ×
4 cenários), **22 ficaram abaixo do anunciado**. Uma confirma (Bun na reinstalação da API Express:
28,4× medido contra ≈ 28× anunciado) e **uma supera** (pnpm no Next.js com cache: 10,5× medido,
IC [9,8; 13,5], contra 6,4×–7,2× anunciados).

As distâncias não são pequenas:

| Caso | Anunciado | Medido (IC 95 %) |
|---|---:|---|
| Bun, `express-api`, cache quente | ≈ 21,2× | **0,36×** [0,23; 0,42] |
| Bun, `express-api`, a frio | ≈ 12,9× | **0,44×** [0,42; 0,53] |
| pnpm, `react-vite`, reinstalação | 42× – 120× | **2,81×** [1,97; 6,33] |

Nos dois primeiros casos o Bun é **mais lento que o npm** justamente onde anuncia ser 13× a 21×
mais rápido. O padrão tem explicação sóbria: os dois fabricantes medem em **Linux**, em projetos
maiores e contra o **npm 12**; nós medimos em **Windows 11**, onde criar milhares de arquivos
pequenos custa caro, com uma API Express de 86 pacotes e contra o **npm 11.19.1** do Node 24 LTS.

**Isto não é acusação de má-fé, e o estudo não a faz.** As quatro ressalvas estavam declaradas
antes de medir ([`proposta.md` §6.3](proposta.md)). O achado é outro, e é sobre quem lê: **um
número de benchmark publicado não transfere de sistema operacional nem de porte de projeto.** O
desvio é grande o bastante para inverter o sinal da decisão em casos reais.

### 1.3 O Yarn PnP é o achado técnico mais forte — e o mais caro de adotar

Entre as três variantes do Yarn (mesmo fabricante, mesmo binário de entrada, mudando só a versão
e o *linker*), o Friedman rejeita a igualdade nas 12 células. O PnP vence 6 delas, e a vantagem
**cresce com o tamanho do projeto**: no Next.js em CI são 8,4 s contra 27,2 s do Berry com
`node-modules` e 33,5 s do Classic.

A razão aparece no número de arquivos. Depois do cenário CI, o PnP cria **2 arquivos** na API
Express e **72** no Next.js, contra 681 a 10.657 das variantes com `node_modules`. Ele não extrai
a árvore: lê os pacotes direto dos arquivos compactados do cache. No Windows, onde cada arquivo
criado passa pelo Defender, é aí que está a diferença.

O preço foi pago na compatibilidade, e é um resultado, não um defeito do experimento: **o PnP não
constrói os dois front-ends com a configuração padrão dos templates oficiais.** O `tsc` não
resolve `types` sem `node_modules/@types`, e o Turbopack do Next 16 não enxerga a API do PnP. Foi
preciso trocar o build por `vite build` e `next build --webpack` — nos **seis** tratamentos, para
não favorecer ninguém. Com esse ajuste, as 2.160 instalações compilaram: `build_ok` em 100 %.

### 1.4 Disco: a diferença entre gerenciadores é maior que em tempo

A pegada total (`disk_mb + cache_mb`) separa mais os tratamentos do que o tempo:

| Gerenciador | `express-api` | `react-vite` | `next-app` |
|---|---:|---:|---:|
| Bun | 2 MB | 93 MB | 346 MB |
| pnpm | 3 MB | 93 MB | 348 MB |
| npm | 3 MB | 124 MB | 438 MB |
| Yarn Berry PnP | 3 MB | 185 MB | 515 MB |
| Yarn Berry node-modules | 5 MB | 199 MB | 727 MB |
| **Yarn Classic** | 6 MB | **1.763 MB** | **1.954 MB** |

O Yarn Classic ocupa **19× mais disco que o Bun** no React + Vite. O motivo foi reproduzido fora
da coleta: ele baixa para o cache os pacotes opcionais de **todas** as plataformas (binários
nativos para Linux, macOS, AIX) e instala no projeto só o da plataforma atual — só os binários do
TypeScript 7 somam ~716 MB. Em uma máquina de desenvolvimento com vários projetos, esse cache não
desaparece.

### 1.5 A adoção acompanha o desempenho, mas isso não prova nada

O **pnpm é ao mesmo tempo o mais rápido entre os não-npm (2,94×) e o mais baixado** (6,4 bilhões
de downloads no último ano, +404 % sobre o ano anterior). O Bun, o segundo em velocidade, é o que
mais cresce (+691 %). O Yarn Classic, o mais lento em CI, é o que menos cresce (+50 %).

Os dois sinais apontam para o mesmo lado. **E o estudo para aí**, por três razões que não são
formalidade:

1. São **5 pontos observacionais**. Qualquer coeficiente de correlação com n = 5 seria ruído com
   aparência de resultado, e não há tratamento atribuído que permita falar de causa.
2. **Download não é uso.** O npm já vem com o Node.js e por isso aparece com 6,2 % dos downloads
   da semana — o inverso do uso declarado no Stack Overflow Survey. Comparar o nível do npm com o
   dos outros é proibido (§4 de [`fonte_downloads.md`](fonte_downloads.md)).
3. O viés **não é igual entre os tratamentos**: o Bun recomenda o próprio instalador, o Berry é
   fixado dentro do projeto. A ordem dos downloads não é a ordem da adoção.

Há ainda uma explicação alternativa que os dados não descartam: o pnpm pode ser mais baixado por
ser o padrão de ferramentas e *templates* populares, e não porque alguém mediu a velocidade.

---

## 2. O que isso significa para quem usa

### 2.1 A decisão depende de onde dói

| Se o seu gargalo é… | Escolha | Por quê, com o número |
|---|---|---|
| **Pipeline de CI** (lockfile, sem cache) | **Yarn Berry PnP**, ou **pnpm** se PnP for inviável | 17,6 s contra 30,4 s do npm por volta (−42 %); o pnpm faz −34 % sem exigir mudança de build |
| **Instalar pela primeira vez** (a frio) | **pnpm** | 25,5 s contra 50,6 s do npm por volta; é o único que nunca perde para o npm |
| **Trocar de branch o dia todo** (reinstalação) | **Yarn Classic** ou **Bun** | 0,23 s e 0,02 s por instalação, contra 0,52 s do npm — mas a diferença inteira cabe em meio segundo |
| **Espaço em disco** | **Bun** ou **pnpm** | 93 MB contra 1.763 MB do Yarn Classic no React + Vite |
| **Não quero mudar nada** | **ficar no npm** é defensável | Ele perde em 39 das 60 comparações, mas **ganha em 12**, e a troca custa lockfile, CI e treino da equipe |

### 2.2 Cinco recomendações práticas

1. **Meça no seu ambiente antes de trocar.** É a lição mais cara do estudo: 22 de 24 promessas de
   fabricante não se confirmaram aqui, e duas inverteram de sinal. O protocolo que usamos está em
   [`protocolo.md`](protocolo.md) e o coletor roda com um comando.
2. **Se o seu CI é Windows, o ganho vem de criar menos arquivos, não de baixar mais rápido.** O
   PnP com 72 arquivos no Next.js contra 10.657 do `node-modules` é a diferença entre 8,4 s e
   27,2 s. E antes de trocar de gerenciador, vale perguntar se o cache do CI está sendo usado:
   com pnpm, sair de `ci` para `warm-cache` leva a volta de 20,0 s para 2,8 s (7×), um ganho
   maior do que trocar npm por pnpm dentro do `ci` (30,4 s → 20,0 s). Configurar o cache é mais
   barato que migrar a equipe.
3. **Trocar para o Yarn Classic por causa da reinstalação é uma troca ruim.** Ele ganha 0,29 s por
   reinstalação e perde 18 s por volta de CI — e leva junto 1,7 GB de cache.
4. **PnP só vale com orçamento para compatibilidade.** Dois dos três projetos deste estudo, ambos
   vindos de templates oficiais, não compilaram sem ajuste no build. O ganho é real e grande; o
   custo é um dia de trabalho e um risco permanente com ferramentas que resolvem módulos no
   sistema de arquivos.
5. **Não escolha pelo número de downloads.** O npm aparece com 6,2 % da fatia e é, com folga, o
   mais usado. A métrica mede quem precisa do registry para se instalar, não quem é usado.

### 2.3 O que uma equipe pode levar daqui sem refazer o estudo

O dataset é público e congelado (`data/processed/runs_all.csv`, sha256 em `manifest.json`), e o
dashboard permite filtrar por projeto e cenário:
<https://experimentacao-lab05-gerenciadores.streamlit.app>. Quem tem um projeto parecido com um
dos três pode ler a célula correspondente direto, em vez de confiar na média.

---

## 3. Limitações

Esta seção existe para delimitar o que foi afirmado acima. A lista completa, com as 4 categorias
de Wohlin et al. (2012), está em [`ameacas.md`](ameacas.md); aqui ficam as que **mudam a leitura
das conclusões**.

### 3.1 A inferência vale para 3 máquinas, não para "Windows"

É a limitação dominante. As 10 repetições de uma máquina **não** são 10 amostras independentes de
"máquinas Windows": compartilham hardware, disco e configuração. No nível que permitiria
generalizar, **n = 3** — e com 3 medianas um Wilcoxon bicaudal não desce de p = 0,25. Os p-valores
que reportamos são sobre repetições, não sobre máquinas (C1).

O que sustenta a confiança, então, não é o p: é que **o sentido do resultado se repete nas 3
máquinas em 48 das 51 comparações significativas**, e que os tamanhos de efeito são grandes pelo
δ de Cliff. Isso é consistência, não generalização.

### 3.2 O estudo mede Windows 11 com Defender ligado, e isso é metade do resultado

O Defender ficou **ligado em todas as máquinas, de propósito**: é a configuração de quase todo
desenvolvedor Windows, e desligá-lo mediria um ambiente que quase ninguém usa. A consequência é
que **o custo por arquivo criado está embutido em tudo** — e é justamente o que faz o PnP brilhar.
Em Linux, ou com uma pasta excluída do antivírus, a ordem pode mudar. Não medimos isso.

### 3.3 Registry local, não a internet

Todas as instalações usaram um Verdaccio local com o mesmo `storage` nas 3 máquinas, o que elimina
latência e variação de rede — e também **elimina a vantagem de quem baixa em paralelo**. A
checagem contra o registry público (#116) manteve o ranking, mas é uma rodada, não um experimento.

### 3.4 Três projetos pequenos ou médios

86, 97 e 60 dependências diretas + transitivas. **Nenhum monorepo**, que é exatamente onde o pnpm
e o Yarn anunciam o maior ganho. As conclusões não cobrem o caso em que esses gerenciadores
deveriam ser mais fortes.

### 3.5 CPU e RAM não sustentam conclusão sobre o Bun

A amostragem é a cada 50 ms, sem complemento do sistema no Windows. O Bun tem razão CPU/tempo de
0,07 a 0,38, contra 0,62 a 1,50 dos outros, e 13 linhas com CPU igual a zero: isso é artefato de
medição, não eficiência. **`wall_s` e disco não são afetados** — só as métricas secundárias (Co1).

### 3.6 Decisões de método que mudam o construto

Três decisões, todas declaradas antes da coleta, e todas com efeito na leitura:

- O npm roda com `--no-audit --no-fund`: medimos "npm como em CI", não o npm de fábrica. A
  auditoria é trabalho que só ele faz por padrão.
- As políticas de idade de versão do pnpm e do Berry foram **desligadas**; sem isso eles falhariam
  onde os outros concluem. Medimos desempenho, não política de segurança.
- O `build` foi ajustado por causa do PnP nos seis tratamentos: o sucesso do PnP vale **nessa
  configuração**.

### 3.7 O controle foi alto, mas não uniforme

Três desvios registrados em [`validacao.md`](validacao.md): a máquina `luisa` suspendeu 39,7 min
no meio da coleta (a lacuna caiu **entre** medições, sem contaminar nenhuma célula); `pedro` rodou
no perfil "Legion Performance Mode" e com build 26100; a RAM livre no início variou de 0,34 GB a
6,62 GB. O desenho em blocos absorve diferença **entre** máquinas, que é o que o pareamento
compara; mas "controlado" aqui quer dizer *auditado*, não *idêntico*.

### 3.8 Downloads não medem adoção

Já tratado na §1.5 e detalhado em [`fonte_downloads.md`](fonte_downloads.md) §4. Vale repetir o
caso mais concreto: 24,1 % de todo o download histórico do nome `bun` é de **outro pacote**, que
ocupava o nome desde 2013. A coluna `tool_era` existe por isso.

---

## 4. Trabalhos futuros

Em ordem do que mais mudaria as conclusões:

1. **Mais máquinas.** É o único caminho para sair de n = 3 e testar a generalização no nível que
   importa (C1, E2).
2. **Linux e macOS.** Se o custo por arquivo é o mecanismo, a ordem deve mudar — e isso é um teste
   da explicação da §1.3, não só uma extensão.
3. **Isolar o Defender** como fator, com pasta excluída e Dev Drive, em vez de mantê-lo fixo
   (I7, E1).
4. **Um monorepo grande** como quarto projeto-carga, onde pnpm e Yarn anunciam o maior ganho (E4).
5. **CPU e RAM com contadores do Windows** (Job Objects ou ETW) em vez de amostragem, para o Bun
   entrar nessas métricas (Co1).
6. **Limpar o cache de arquivos do Windows** entre as medições do cenário `cold` (I2).
7. **Refatorar `src/specs.py`** para registrar em `media_type` só o disco da pasta de trabalho
   (Co2) — adiado porque mudar o coletor agora deixaria os três blocos com formatos diferentes.

---

## Referências

- Hurlbert, S. H. (1984). Pseudoreplication and the design of ecological field experiments.
  *Ecological Monographs*, 54(2), 187–211.
- Wohlin, C. et al. (2012). *Experimentation in Software Engineering*. Springer.
- Basili, V. R., Caldiera, G., Rombach, H. D. (1994). The Goal Question Metric Approach.
