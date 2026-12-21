# Fonoclama Automático

Programa em Python que toca automaticamente, nos horários programados, a rotina de uma organização militar anunciada no fonoclama.

## Por que existe

Hoje a rotina é tocada a viva voz. O programa automatiza os toques: cada áudio é agendado uma vez e reproduzido no horário e nos dias definidos.

## Funcionalidades

- Disparo automático dos toques no horário agendado
- Escolha dos dias da semana de cada toque
- Biblioteca de áudios em MP3
- Controle de volume
- Parar um toque em execução e excluir toques
- Rotina salva em `rotina.json`, mantida após fechar o programa
- Cinco layouts: Painel, Rotina, Operador, Linha do tempo e Modo TV

## Requisitos

- Python 3
- Computador ligado a uma caixa de som (o programa usa a saída de áudio padrão do sistema)
- Bibliotecas: `customtkinter`, `Pillow` e `pygame`

## Instalação e execução

```bash
python -m venv venv

# Windows
venv\Scripts\activate
# Linux
source venv/bin/activate

pip install customtkinter Pillow pygame
python fonoclama.py
```

## Estrutura do projeto

```
.
├── fonoclama.py    # interface e lógica do programa
├── rotina.json     # toques agendados
├── audios/         # arquivos MP3
└── logos/          # logos exibidos na interface
```

## Como usar

1. Abra o programa e cadastre um toque, escolhendo o arquivo de áudio.
2. Defina o horário e os dias da semana.
3. Deixe o programa aberto: os toques disparam sozinhos.

> O programa só toca se estiver aberto e com o computador ligado, sem suspender. Confira também o relógio do sistema e o volume da caixa de som.

## Próximos passos

- [ ] Tolerar pequenos atrasos no disparo, sem repetir um toque já executado
- [ ] Buscar o próximo toque nos próximos 7 dias
- [ ] Registrar execuções e erros em arquivo de log
- [ ] Gravar o `rotina.json` de forma segura (arquivo temporário + `os.replace`)
- [ ] Adicionar botão de pausar
- [ ] Listar cada áudio uma única vez na Biblioteca e fazer a busca funcionar
- [ ] Marcar como "Tocado" apenas o que de fato tocou
- [ ] Pequenas correções no código (exclusão de toque, estado de reprodução e relógio da linha do tempo)
- [ ] Separar as funções e a interface gráfica em arquivos diferentes

## Autor

Desenvolvido por Matheus Tavares Gomes.
