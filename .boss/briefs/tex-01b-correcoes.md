# tex-01b — correções das texturas (revisão do Claude sobre `.boss/tex/contato_tile.png`)

Mesmas regras de `.boss/briefs/tex-01-texturas.md` / `tex-00-contexto.md`. Edite só `Fonte~/gerar_texturas_vila.py` e regenere SÓ os PNG
abaixo (modo seletivo). Os outros 14 PNG estão APROVADOS e não podem mudar (confira o SHA-256 antes/depois). A tex-02 continua rodando
em paralelo (gerar_vilarejo.py, FBX): não toque.

1. **RebocoSujo**: os descascados são o MESMO recorte carimbado, todos na mesma orientação: a repetição salta aos olhos. Cada descascado
   com forma própria (contorno irregular gerado por ruído, tamanhos de 25 a 90 px, alguns alongados na vertical, alguns na horizontal),
   distribuição irregular (aglomerados perto de "rodapé" e cantos do tile, áreas limpas grandes). Mantenha fuligem/umidade, mas os
   escorridos devem ser visíveis (hoje quase somem).
2. **Reboco**: limpo demais, parece cor chapada de longe. Mantenha claro, mas: manchas largas mais visíveis (±6-7%, com leve variação de
   matiz quente/fria), pinceladas largas e suaves, 4-6 trincas finas realmente visíveis, descascados com formas DIFERENTES entre si
   (mesma regra do item 1, só 3-4 pequenos, <= 5% da área).
3. **MadeiraQueimada**: lê como calçamento de pedra. Precisa ler como VIGA CARBONIZADA: células alongadas no sentido da fibra (vertical,
   proporção 1:2.5 a 1:4), em fileiras desencontradas, frestas mais largas e escuras, faixas verticais de fibra ainda visíveis em parte
   da área (sem células), alguns veios marrom-avermelhados opacos nas frestas.
4. **Porta / PortaEscura**: as lascas parecem confete espalhado por igual. Menos lascas (6-10 por tile), tamanhos variados (algumas
   maiores, alongadas na fibra), agrupadas em 2-3 regiões de desgaste; o resto da tinta íntegro, com a fibra sutil.
5. **Cobre**: ficou ROSA. Matiz alvo do tex-00 (#E5AD81, cobre-bronze quente; não salmão, não laranja saturado). Faixas de reflexo
   pintadas visíveis; verdete em POUCAS manchas maiores, agrupadas (2-3 por tile, <= 6%), não pintas espalhadas.
6. **Latao**: as pintas de pátina ciano espalhadas parecem confete. Troque por 1-2 manchas pequenas de pátina agrupadas por tile, mais
   oxidação marrom-esverdeada suave; faixas de reflexo mais nítidas (como latão pintado de anime).

Checagem: regenere `.boss/tex/contato_tile.png` e `contato_escala.png` (todas as 20), tabela da cor média / Δ luminância das 7
corrigidas, SHA-256 das 14 aprovadas inalterado. Olhe com olho crítico antes de terminar.
Relatório curto.
