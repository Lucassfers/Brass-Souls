# det-02 — floreiras com folhagem e flores (janelas, Casa da Roda e floreira solta)

Leia antes `.boss/briefs/det-00-contexto.md`. Depende do det-01 (mesmo arquivo).

## Problema
As floreiras usam flores da Synty (`Flowers_02/03`) que parecem cogumelos de palito, ralas, numa caixa lisa. A hera nova (aprovada)
usa cartões com textura + shader anime; as floreiras devem seguir essa linguagem.

## Files
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`: `flower_box()`, o bloco da floreira solta (`# 10) Floreira`), lista nova
  `FLORES` + join em `finish_model` (igual ao `HERA`), `mat("Flores", (0.9, 0.8, 0.95))`.
- Novo: `Assets/Art/Models/Vilarejo/Fonte~/gerar_flores.py` -> `Assets/Art/Models/Vilarejo/Materiais/Flor_Atlas.png` (copie o estilo de
  `Fonte~/gerar_folha_hera.py`: numpy + PIL, supersampling, alpha recortado).
- Copiar: os 6 FBX das casas e `SM_Floreira.fbx`.

## Atlas de flores (2x2, 256 px por célula, COM COR na textura; o material na Unity será branco)
0 roxa de 5 pétalas com miolo amarelo; 1 margarida branca com miolo amarelo; 2 trio de florzinhas amarelas; 3 rosa de 5 pétalas.
Pétalas arredondadas, miolo simples, contorno sutil mais escuro. (Design: flores roxas, brancas e amarelas como pontuação.)

## Plantio (função compartilhada pela floreira de janela, a da Casa da Roda e a solta)
- **Caixa**: mantenha as dimensões; acrescente 2 frisos horizontais de Madeira na frente (tábuas), cantoneiras de latão nas 2 quinas
  da frente, 2 mãos-francesas de Ferro sob a caixa (só nas de parede); terra em `Terra` no lugar do `Rejunte`.
- **Folhagem**: monte de cartões de folha (atlas `Hera_Folha`, material `HeraFolhas`, lista `HERA`, MESMA técnica de `ivy()`: quad com
  UV de um quadrante, normais customizadas = normalize(0.65*local do monte + 0.35*cima), cor de vértice `LumpOcclusion` com ao**2.2)
  num meio-elipsoide sobre a terra (comprimento = caixa, profundidade 0.30, altura 0.20), cartões de 0.10-0.15, ~40 por metro.
- **Pendentes**: 3-5 raminhos caindo pela frente (0.15-0.45 m) com folhas de 0.08-0.11 ao longo de uma curva; na floreira solta, dos
  dois lados compridos.
- **Flores**: cartões com o `Flor_Atlas` (material `Flores`, lista `FLORES` -> filho `SM_<modelo>_Flores`, mesmas normais/cor de
  vértice), ~1 a cada 6 cm de caixa, 0.07-0.11 m, sobre o monte, viradas para cima-e-para-fora; por caixa 1 cor dominante + ~25%
  margaridas brancas (RNG local com a posição da caixa).
- Em RUIN: folhagem com metade da densidade e só 30% das flores.

## Sorteio global
Burn exato do que o código antigo chamava:
- `flower_box`: `random.choice` de 4 (fl); por flor: `random.choice` de 2, `random.random()`, `random.random()`, `random.random()` e, só
  se esse último for >= 0.7, `random.choice` de 3.
- floreira solta: por flor (3): `random.choice` de 2, `random.random()`, `random.choice` de 3.
RANDSTATE igual em todos os modelos (det-00).

## Checagens
RANDSTATE; tris antes -> depois dos 7 FBX; renders EEVEE (folhas/flores com as texturas e alpha clip) `.boss/renders/det02-*.png`:
floreira de janela de perto, floreira da Casa da Roda, floreira solta, casa destruída. ANTES|DEPOIS lado a lado.

## Done when
Só `gerar_vilarejo.py`, `gerar_flores.py`, `Flor_Atlas.png` e os 7 FBX novos/alterados (além dos já existentes); RANDSTATE igual.
