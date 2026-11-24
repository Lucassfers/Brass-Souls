Continue o brief caldeira-04-anim de onde parou (você bateu no limite de uso). O builder `ArtSource/Caldeira/tools/CaldeiraActivateBuilder.cs` e as prévias existem. O .anim ainda NÃO foi salvo e o controller NÃO foi alterado. Mesmas regras e mesmos Files do brief original (`.boss/briefs/caldeira-04-anim.md`, releia).

Revisão do chefe sobre `UIReview/Visual/caldeira_anim_sheet.png` e `caldeira_anim_close.png`. Corrija antes de salvar:
1. Pegada: em 0,55–1,40 as duas mãos ficam amontoadas num ponto só do aro, o antebraço atravessa a roda e os dedos não envolvem o aro. Quero:
   - duas pegadas separadas, em lados opostos do aro (tipo 10h e 2h, ≥ 20 cm entre as palmas);
   - a palma encostada no aro e os dedos fechados em volta dele;
   - nenhum antebraço atravessando a roda nem o corpo da caldeira.
   Se a roda não permitir isso da posição atual, mude o ponto de ativação.
2. Recuo em 1,60: o meio passo para trás quase não aparece. Ele tem que ser legível, com tranco no tronco e um pé recuando ~0,25 m.
3. Proteção do rosto em 2,00–2,50: hoje o braço só fica esticado para a frente. Quero:
   - antebraço direito na horizontal na frente do rosto, cotovelo para cima e para fora;
   - cabeça virada para o lado oposto da chaminé, ombros encolhidos;
   - punho ≤ 22°.
4. Prévias: além da câmera atual, gere `UIReview/Visual/caldeira_anim_sheet_front.png` com a câmera do outro lado, vendo a frente/lateral do jogador (rosto e peito visíveis) e a roda. Use os mesmos tempos.
5. Depois termine tudo o que o brief original pede: "save", estado no Humanoid.controller, "verify" com os números, as prévias de novo e o relatório final (ponto de ativação local + yaw, raio do CharacterController, números do verify).
