# Monitor de bateria para fones sem fio

Aplicativo para Windows que mostra a bateria de fones compatíveis e avisa quando a carga chega a 100%.

## Recursos

- Painel escuro com indicador de bateria e atualização automática.
- Um toque de aproximadamente meio segundo avisa quando a carga chega a 30% ou menos e quando atinge 100%. O monitor continua em segundo plano, sem abrir janelas nem enviar notificações.
- O aviso de bateria baixa volta a ficar disponível acima de 30% e o de carga completa, abaixo de 100%. Abra o painel pela bandeja para consultar a carga e a mensagem correspondente.
- Ícone próprio na bandeja do sistema com percentual da bateria.
- Opção para iniciar com o Windows e abrir minimizado.
- Leitura de Bluetooth LE pelo serviço padrão de bateria e de níveis Bluetooth/HFP que o Windows publica.
- Leitor dedicado para o Corsair HS80 RGB Wireless original por USB/receptor sem fio.

## Baixar e instalar no Windows

1. Abra a página [Releases](https://github.com/Pedriinn1110/monitor_bateria_hs80/releases/latest) e baixe `MonitorBateriaFones.zip`.
2. Extraia o ZIP inteiro para uma pasta, por exemplo `Documentos\\MonitorBateriaFones`. Não execute o EXE de dentro do ZIP.
3. Abra `MonitorBateriaFones.exe`.
4. Marque **Iniciar com o Windows** no painel para iniciar minimizado ao entrar no Windows.

O pacote inclui os componentes necessários e não exige instalar Python. Mantenha a pasta extraída completa, pois o executável depende dos arquivos que vêm junto no ZIP.

## Executar pelo código-fonte

Requer Windows 10/11 e Python 3. `iniciar_monitor.bat` instala as dependências e abre o programa. Para gerar o pacote Windows, execute `compilar_windows.bat`; a saída fica em `dist\\MonitorBateriaFones`.

## Compatibilidade

Não existe um protocolo universal de bateria para fones. A leitura genérica funciona se o fone expõe o Bluetooth LE Battery Service padrão ou se o Windows publica a bateria do dispositivo. Alguns fones só mostram a carga no aplicativo da própria marca, e receptores USB proprietários podem exigir leitores específicos. O suporte dedicado Corsair neste projeto cobre o HS80 RGB Wireless original; outros modelos Corsair ainda podem não ser reconhecidos.

A estimativa de autonomia de 20 horas é específica do HS80 RGB Wireless original. Para outros modelos, o programa mostra o nível de bateria disponível sem inventar uma autonomia nominal.


## Arquivos principais

- `monitor_bateria_fones.py`: interface e leitores de bateria.
- `iniciar_monitor.bat`: execução pelo código-fonte.
- `compilar_windows.bat`: geração do pacote Windows com PyInstaller.
- `alerta_bateria.wav`: som dos dois avisos, convertido de `lucadialessandro-alert-sound-230091.mp3`. Mantenha o WAV junto do script ao executar pelo código-fonte.
- `icone_fones.ico`: ícone da aplicação.
- `requirements.txt`: dependências Python.
