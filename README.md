# Monitor de bateria para fones sem fio

Aplicativo para Windows que mostra a bateria de fones sem fio compatíveis, consulta o dispositivo automaticamente e avisa quando a carga chega a 100%.

## Recursos

- Painel escuro com indicador circular de bateria.
- Consulta manual e atualização automática a cada 20 segundos.
- Estimativa de autonomia restante baseada na autonomia máxima anunciada de 20 horas.
- Aviso visual e sonoro ao completar a carga.
- Compatibilidade genérica com Bluetooth LE (Battery Service) e com níveis HFP que o Windows já publica.
- Leitura pelo receptor sem fio ou USB direto do Corsair HS80 RGB Wireless original.
- Arquitetura preparada para adicionar protocolos de outras marcas e receptores proprietários.
- Ícone na área de notificação com a porcentagem da bateria.
- Opção para iniciar com o Windows e abrir minimizado na área de notificação.

## Requisitos

- Windows 10 ou 11.
- Python 3 instalado, incluindo o iniciador `py`.
- Bluetooth no computador para leitura genérica de bateria via Windows ou Bluetooth LE.
- O Corsair HS80 RGB Wireless original continua compatível pelo receptor USB ou cabo.

Não existe um protocolo universal para todos os fones. A leitura genérica funciona quando o fone publica o serviço padrão Battery Service via GATT ou quando o Windows já conhece a bateria Bluetooth/HFP do dispositivo. Receptores USB proprietários podem usar protocolos próprios e exigir leitores específicos. O HS80 MAX e o HS80 com fio ainda não têm leitores Corsair específicos neste projeto.

## Iniciar

1. Baixe ou clone este repositório.
2. Dê dois cliques em `iniciar_hs80.bat`.
3. O iniciador instala `hidapi`, `pystray`, `Pillow` e `bleak` se necessário e abre o painel.

O fone Bluetooth precisa estar ligado e próximo do computador. O HS80 precisa estar ligado e usar o receptor USB ou cabo.

O percentual aparece no ícone da área de notificação; passe o cursor sobre ele para ver o estado completo. Fechar a janela a recolhe para a bandeja.

Marque **Iniciar com o Windows** no painel para ativar a inicialização automática. O aplicativo será aberto minimizado na área de notificação, sem janela de terminal. Para sair do programa, clique com o botão direito no ícone e escolha **Sair**. Se o ícone estiver entre os ocultos, abra a seta `^` perto do relógio do Windows e arraste-o para a área principal, se preferir.

## Estimativa de autonomia

A estimativa baseada nas 20 horas nominais da Corsair é exibida apenas para o HS80 original. Para outros modelos, a autonomia varia e ainda não é inferida automaticamente.

## Ícone

`hs80_icon.ico` contém o ícone do monitor e é aplicado à janela e ao botão do programa na barra de tarefas. Para usá-lo no atalho, crie um atalho para `iniciar_hs80.bat`, abra **Propriedades → Atalho → Alterar ícone** e selecione esse arquivo. Atalhos do Windows (`.lnk`) não são incluídos porque guardam o caminho local de cada computador.

## Arquivos

- `hs80_aviso.py` — interface e leitura da bateria.
- `iniciar_hs80.bat` — instala a dependência e inicia o painel.
- `requirements.txt` — dependências Python.
- `hs80_icon.ico` — ícone do aplicativo.
