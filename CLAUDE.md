# CLAUDE.md

Orientações para o Claude Code neste repositório.

## Projeto

DrumMR: ferramenta pessoal de aprendizado de bateria com cara de jogo, em realidade mista no
Meta Quest 3. O jogador vê a bateria eletrônica real pelo passthrough; uma esteira de notas
flutua à frente e a peça real acende no instante da batida. Unity 6000.3.27f2, template
Mixed Reality (OpenXR, XRI, AR Foundation, Unity OpenXR: Meta), URP.

O plano completo, com o porquê de cada decisão, escopo de PoC, MVP e produto final, e os
marcos da PoC, está em [../PLANO.md](../PLANO.md). Consultar antes de decisões de escopo.

## Estrutura

```
VRDrums/                  raiz do repositório
  VRDrums/                projeto Unity
    Assets/VRDrums/       todo código e conteúdo autoral (Core, Presentation, Tests, Content)
  docs/                   documentação do DrumMR
  tools/hooks/            verificação de padrões usada pelo hook do Claude Code
```

Conteúdo do template (`MRTemplateAssets`, `Samples`, `XRI`) fica intocado até a limpeza
planejada após a PoC. Nada autoral nasce fora de `Assets/VRDrums/`.

## Arquitetura

- **Core**: C# sem MonoBehaviour, ScriptableObject, cena ou pacotes XR. Pode usar tipos
  matemáticos da Unity (`Vector3`, `Quaternion`). Modelo de conteúdo, leitura de MIDI,
  relógio de execução, calibração e máquina de estados. Coberto por testes EditMode.
- **Presentation**: MonoBehaviours finos que leem o Core e desenham. Depende do Core, nunca
  o contrário (garantido pelos asmdefs e por um teste de arquitetura).
- SOLID pragmático. Núcleo funcional: funções do Core recebem tudo por parâmetro, inclusive o
  tempo atual. Interface só com dois usos reais. Sem singletons nem `FindObjectOfType`;
  referências ligadas no Inspector, configurações em ScriptableObjects.
- Cena única; estados (Calibração, Menu, Contagem, Execução) ligam e desligam painéis.

## Testes

Testes EditMode cobrem o Core. Nomes e mensagens de falha descrevem o que quebra no app
("a nota da caixa não caiu no tempo 2"), não só o valor esperado. O teste prático no headset
é por build APK (o Link não é suportado na GPU do PC de desenvolvimento).

Batchmode, com o editor fechado:

```bash
"D:/Unity/6000.3.27f2/Editor/Unity.exe" -batchmode -quit -projectPath "D:/ChillestCapybara/VRProj/VRDrums/VRDrums" -runTests -testPlatform EditMode -testResults "Logs/editmode-results.xml" -logFile "Logs/batch.log"
```

## Convenções

### Idioma
Código, identificadores e comentários em inglês. Documentação e textos ao usuário em
português, com acentuação correta.

### Comentários
- Prioridade: legível por humanos. Só lendo os comentários, quem chega ao projeto entende o
  propósito e o motivo de cada arquivo, classe e função importante.
- Apenas `//`, ou `/* ... */` para um comentário mais longo. Nunca `///`.
- Sucintos, até 3 linhas sempre que possível. Quando necessário, dizer o que a função recebe,
  o que produz e por que existe. Explicar o porquê e o não óbvio, não o quê.
- Classes, structs, enums, interfaces e métodos levam comentário quando o propósito não é
  óbvio pelo nome.
- Nunca comentar sobre a tarefa em andamento ("fix for", "novo comportamento", "TODO").

### Símbolos
Sem em-dash, en-dash ou setas (Unicode ou digitadas como `->` e `=>`) em comentários e
documentos. Reescrever a frase. Em código C#, `=>` é sintaxe e está liberado.

### Documentação
Legível e pouco verbosa, no mesmo espírito dos comentários.

### Git
- A decisão de commitar é sempre do usuário. Nunca executar commit, push ou outras escritas
  no git; apenas sugerir checkpoints quando houver algo self-contained e testável.
- Mensagens de commit curtas, dizendo só o que foi feito (o motivo está nos comentários).
- Nunca assinar commits nem adicionar coautoria (`Co-Authored-By` ou similar).
- `Content/Private/` (transcrições de terceiros e áudios) nunca entra no git.

## Hook de padrões

`.claude/settings.json` roda `tools/hooks/check_standards.py` após cada Edit ou Write.
Escopo: `.cs` em `VRDrums/Assets/VRDrums/`, `.md` em `docs/`, `README.md` e `CLAUDE.md`.

- **Bloqueia** (corrigir antes de seguir): traços e setas Unicode; `->` ou `=>` em comentários
  e no texto de `.md`; `///`.
- **Avisa** (revisar): tipo ou método público sem comentário acima; mais de 3 linhas seguidas
  de `//`; palavras de comentário sobre a tarefa.

Após alterar o script, rodar `python tools/hooks/check_standards.py --selftest`.
O hook só carrega em sessões abertas nesta pasta (`VRProj/VRDrums/`).
