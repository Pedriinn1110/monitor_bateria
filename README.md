# Monitor de bateria — Corsair HS80 RGB Wireless

Aplicativo simples para Windows que mostra a porcentagem da bateria do **Corsair HS80 RGB Wireless original**, consulta o dispositivo automaticamente e avisa quando a carga chega a 100%.

## Recursos

- Painel escuro com indicador circular de bateria.
- Consulta manual e atualização automática a cada 20 segundos.
- Estimativa de autonomia restante baseada na autonomia máxima anunciada de 20 horas.
- Aviso visual e sonoro ao completar a carga.
- Leitura pelo receptor sem fio ou por USB direto.
- Ícone na área de notificação com a porcentagem da bateria.
- Opção para iniciar com o Windows e abrir minimizado na área de notificação.

## Requisitos

- Windows 10 ou 11.
- Python 3 instalado, incluindo o iniciador `py`.
- Corsair HS80 RGB Wireless original ligado e conectado pelo receptor USB ou por cabo.

O HS80 MAX e o HS80 com fio usam outros protocolos e não são suportados por este monitor.

## Iniciar

1. Baixe ou clone este repositório.
2. Dê dois cliques em `iniciar_hs80.bat`.
3. O iniciador instala `hidapi`, `pystray` e `Pillow` se necessário e abre o painel.

O headset precisa estar ligado para fornecer a leitura de bateria. Pelo receptor sem fio, mantenha o receptor conectado ao computador.

O percentual aparece no ícone da área de notificação; passe o cursor sobre ele para ver o estado completo. Fechar a janela a recolhe para a bandeja.

Marque **Iniciar com o Windows** no painel para ativar a inicialização automática. O aplicativo será aberto minimizado na área de notificação, sem janela de terminal. Para sair do programa, clique com o botão direito no ícone e escolha **Sair**. Se o ícone estiver entre os ocultos, abra a seta `^` perto do relógio do Windows e arraste-o para a área principal, se preferir.

## Estimativa de autonomia

A estimativa é calculada proporcionalmente ao nível de bateria, usando 20 horas como referência. A Corsair anuncia até 20 horas para o HS80 RGB Wireless original. O tempo real depende do volume, da iluminação RGB, do uso e do desgaste da bateria.

## Ícone

`hs80_icon.ico` contém o ícone do monitor. Para usá-lo, crie um atalho para `iniciar_hs80.bat`, abra **Propriedades → Atalho → Alterar ícone** e selecione esse arquivo. Atalhos do Windows (`.lnk`) não são incluídos porque guardam o caminho local de cada computador.

## Arquivos

- `hs80_aviso.py` — interface e leitura da bateria.
- `iniciar_hs80.bat` — instala a dependência e inicia o painel.
- `requirements.txt` — dependências Python.
- `hs80_icon.ico` — ícone do aplicativo.
