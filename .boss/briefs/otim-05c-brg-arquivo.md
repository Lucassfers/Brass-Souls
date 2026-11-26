Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: persistir em disco `m_BrgStripping: 0` em `ProjectSettings/GraphicsSettings.asset`.
O Claude confirmou que o valor EM MEMÓRIA no Editor já é 0 (otim-05b aplicou, mas a Unity não gravou). Então a edição de texto fica
consistente com a memória, do mesmo jeito que o otim-05 gravou o valor 2.

Files (só este): `ProjectSettings/GraphicsSettings.asset`

Troque a linha `  m_BrgStripping: 2` por `  m_BrgStripping: 0`. Preserve as quebras de linha do arquivo (CRLF/LF como estão). Nada mais. Não use a Unity.

Done when: `git diff ProjectSettings/GraphicsSettings.asset` vazio (o arquivo volta a ser idêntico ao do commit).
