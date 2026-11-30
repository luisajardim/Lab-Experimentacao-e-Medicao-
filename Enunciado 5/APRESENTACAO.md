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

*(a escrever pela Luísa)*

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
