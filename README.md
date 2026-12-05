# Monitor de bateria para fones sem fio

Aplicativo para Windows que mostra a bateria de fones compatíveis e avisa quando a carga chega a 100%.

## Recursos

- Painel escuro com indicador de bateria e atualização automática.
- Aviso visual e sonoro quando a carga completa.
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

### Diagnóstico do COUGAR OMNES ESSENTIAL

O dongle desse modelo (`223D:8900`) é identificado como áudio USB e controle HID, mas o Windows não apresenta uma interface de bateria padrão. Para investigar se ele envia a carga em relatórios HID próprios, baixe `DiagnosticoCougar.exe` na página de Releases, execute com o dongle conectado e o fone ligado e aguarde 90 segundos. Durante a captura, pressione uma vez os controles de volume e microfone. O utilitário só lê relatórios HID recebidos; não envia comandos ao fone. Envie o arquivo `Captura_Cougar_HID.txt` gerado na Área de Trabalho para que o protocolo possa ser analisado. Esse utilitário é apenas diagnóstico e ainda não adiciona suporte de bateria ao monitor.

## Arquivos principais

- `monitor_bateria_fones.py`: interface e leitores de bateria.
- `iniciar_monitor.bat`: execução pelo código-fonte.
- `compilar_windows.bat`: geração do pacote Windows com PyInstaller.
- `icone_fones.ico`: ícone da aplicação.
- `requirements.txt`: dependências Python.
