const languageRows = [
  ["接收目录不可用，请在隔空投送面板中重新设定文件夹。", "The receiving folder is unavailable. Choose another folder in the AirDrop panel.", "La carpeta de destino no está disponible. Elige otra en el panel de AirDrop.", "Le dossier de réception est indisponible. Choisissez-en un autre dans le panneau AirDrop.", "保存先が使えません。AirDrop パネルでフォルダを選び直してください。", "수신 폴더를 사용할 수 없습니다. AirDrop 패널에서 폴더를 다시 선택하세요.", "Der Empfangsordner ist nicht verfügbar. Wähle im AirDrop-Bereich einen anderen Ordner."],
  ["正在查找附近的设备…", "Looking for nearby devices…", "Buscando dispositivos cercanos…", "Recherche d’appareils à proximité…", "近くのデバイスを検索中…", "주변 기기 검색 중…", "Suche nach Geräten in der Nähe…"],
  ["正在连接设备", "Connecting to device", "Conectando con el dispositivo", "Connexion à l’appareil", "デバイスに接続中", "기기에 연결 중", "Verbindung wird hergestellt"],
  ["等待设备回应", "Waiting for device response", "Esperando respuesta del dispositivo", "En attente d’une réponse de l’appareil", "デバイスの応答待ち", "기기 응답 대기 중", "Warten auf Geräteantwort"],
  ["等待接收回执", "Waiting for delivery confirmation", "Esperando confirmación de entrega", "En attente de confirmation de réception", "受信確認待ち", "수신 확인 대기 중", "Warten auf Empfangsbestätigung"],
  ["取消发送", "Cancel send", "Cancelar envío", "Annuler l’envoi", "送信をキャンセル", "전송 취소", "Senden abbrechen"],
  ["正在取消发送", "Cancelling send", "Cancelando envío", "Annulation de l’envoi", "送信をキャンセル中", "전송 취소 중", "Senden wird abgebrochen"],
  ["发送已取消", "Send cancelled", "Envío cancelado", "Envoi annulé", "送信をキャンセルしました", "전송 취소됨", "Senden abgebrochen"],
  ["发送进度长时间未更新，请重新选择设备。", "Transfer stalled. Select the device again.", "Envío detenido. Vuelve a elegir el dispositivo.", "Envoi interrompu. Sélectionnez à nouveau l’appareil.", "送信が停止しました。デバイスを選び直してください。", "전송이 멈췄습니다. 기기를 다시 선택하세요.", "Übertragung hängt. Wähle das Gerät erneut aus."],
  ["请稍后重试取消发送。", "Try cancelling again in a moment.", "Intenta cancelar de nuevo en unos instantes.", "Réessayez d’annuler dans un instant.", "しばらくしてからもう一度キャンセルしてください。", "잠시 후 다시 취소해 주세요.", "Versuche gleich noch einmal abzubrechen."],
  ["检查与配置", "Check and set up", "Comprobar y configurar", "Vérifier et configurer", "確認とセットアップ", "확인 및 설정", "Prüfen und einrichten"],
  ["无法打开隔空投送配置工具", "Could not open AirDrop setup", "No se pudo abrir el asistente de AirDrop", "Impossible d’ouvrir la configuration AirDrop", "AirDrop 設定ツールを開けません", "AirDrop 설정 도구를 열 수 없습니다", "AirDrop-Einrichtung lässt sich nicht öffnen"],
  ["已收到连接，正在查找可回传的设备。","Incoming connection detected. Looking for a device that can receive files back.","Conexión entrante detectada. Buscando un dispositivo que pueda recibir archivos de vuelta.","Connexion entrante détectée. Recherche d’un appareil pouvant recevoir des fichiers en retour.","接続を検出しました。ファイルを送り返せるデバイスを探しています。","연결이 감지되었습니다. 파일을 다시 보낼 수 있는 기기를 찾고 있습니다.","Eingehende Verbindung erkannt. Suche nach einem Gerät, an das Dateien zurückgesendet werden können."],
  ["头像仅在本机显示","Only visible on this PC","Solo se muestra en este PC","Visible uniquement sur ce PC","この PC にのみ表示されます","이 PC에서만 표시됩니다","Nur auf diesem PC sichtbar"],
  ["电脑的蓝牙广播正在排队，系统会自动重试。","Bluetooth advertising is queued on this PC. Retrying automatically.","El anuncio Bluetooth está en espera. Se reintentará automáticamente.","Diffusion Bluetooth en attente. Un nouvel essai sera effectué automatiquement.","PC の Bluetooth 広告は待機中です。自動的に再試行します。","PC의 Bluetooth 광고가 대기 중입니다. 자동으로 다시 시도합니다.","Bluetooth-Werbung wartet auf einen freien Platz. Der nächste Versuch erfolgt automatisch."],
  ["Windows 蓝牙广播暂不可用，仍在通过无线直连查找。请在 iPhone 上打开“分享 → 隔空投送”。","Windows Bluetooth advertising is unavailable. Still searching over AWDL. Open Share → AirDrop on your iPhone.","Windows no puede emitir por Bluetooth. La búsqueda por AWDL continúa. Abre Compartir → AirDrop en el iPhone.","La diffusion Bluetooth de Windows est indisponible. La recherche AWDL continue. Ouvrez Partager → AirDrop sur l’iPhone.","Windows で Bluetooth 広告を送信できません。AWDL で検索中です。iPhone で「共有 → AirDrop」を開いてください。","Windows Bluetooth 신호를 보낼 수 없어 AWDL로 계속 검색합니다. iPhone에서 공유 → AirDrop을 여세요.","Windows kann derzeit kein Bluetooth-Signal senden. Die Suche über AWDL läuft weiter. Öffne auf dem iPhone „Teilen → AirDrop“."],
  ["蓝牙广播未启动，仍在查找附近的接收设备。","Bluetooth advertising has not started. Still looking for nearby receivers.","La emisión Bluetooth no se ha iniciado. Se siguen buscando receptores cercanos.","La diffusion Bluetooth n’a pas démarré. La recherche d’appareils à proximité continue.","Bluetooth 広告が開始されていません。近くの受信デバイスを検索中です。","Bluetooth 광고가 시작되지 않았습니다. 주변 수신 기기를 계속 찾고 있습니다.","Bluetooth-Werbung nicht gestartet. Die Suche nach Geräten in der Nähe läuft weiter."],
  ["未收到完成回执，请先在对方设备上检查文件。","No delivery confirmation. Check the receiving device before trying again.","Sin confirmación. Comprueba los archivos en el dispositivo de destino antes de reintentar.","Aucune confirmation reçue. Vérifiez les fichiers sur l’appareil destinataire avant de réessayer.","完了通知が届きませんでした。再送の前に相手のデバイスを確認してください。","완료 확인을 받지 못했습니다. 재전송 전에 받는 기기의 파일을 확인하세요.","Keine Empfangsbestätigung. Prüfe vor einem erneuten Versuch die Dateien auf dem Zielgerät."],
  ["设备已离线，请重新选择接收设备。","Device offline. Select the receiver again.","Dispositivo sin conexión. Vuelve a elegir el receptor.","Appareil hors ligne. Sélectionnez à nouveau le destinataire.","デバイスがオフラインです。送信先を選び直してください。","기기가 오프라인입니다. 받는 기기를 다시 선택하세요.","Gerät offline. Wähle das Zielgerät erneut aus."],
  ["设备已更换，请重新选择接收设备。","The receiver changed. Select the device again.","El receptor ha cambiado. Vuelve a elegir el dispositivo.","Le destinataire a changé. Sélectionnez de nouveau l’appareil.","受信デバイスが変わりました。送信先を選び直してください。","받는 기기가 변경되었습니다. 기기를 다시 선택하세요.","Der Empfänger hat sich geändert. Wähle das Gerät erneut aus."],
  ["对方没有响应，请确认已允许隔空投送。","No response. Check that the receiver allows AirDrop.","No hay respuesta. Comprueba que el receptor permita AirDrop.","Aucune réponse. Vérifiez que le destinataire autorise AirDrop.","応答がありません。相手が AirDrop を許可しているか確認してください。","응답이 없습니다. 상대방이 AirDrop을 허용했는지 확인하세요.","Keine Antwort. Prüfe, ob AirDrop am Zielgerät zugelassen ist."],
  ["无法连接对方，请重新查找设备。","Could not connect. Search for devices again.","No se pudo conectar. Busca los dispositivos de nuevo.","Connexion impossible. Relancez la recherche d’appareils.","接続できません。もう一度デバイスを検索してください。","연결할 수 없습니다. 기기를 다시 검색하세요.","Verbindung fehlgeschlagen. Suche erneut nach Geräten."],
  ["对方已拒绝","Declined by the receiver","El receptor ha rechazado la solicitud","Refusé par le destinataire","相手が辞退しました","상대방이 거절했습니다","Vom Empfänger abgelehnt"],
  ["附近有设备未允许此电脑投送。请确认对方已开启“所有人（10 分钟）”。","A nearby device isn’t accepting transfers from this PC. Check that “Everyone for 10 Minutes” is enabled.","Un dispositivo cercano no acepta envíos de este PC. Comprueba «Todos durante 10 minutos».","Un appareil à proximité refuse les envois de ce PC. Vérifiez que « Tout le monde pendant 10 minutes » est activé.","近くのデバイスがこの PC からの転送を許可していません。「すべての人（10 分間のみ）」を確認してください。","주변 기기가 이 PC의 전송을 허용하지 않습니다. ‘모든 사람에 대해 10분 동안’ 설정을 확인하세요.","Ein nahes Gerät akzeptiert keine Dateien von diesem PC. Prüfe, ob „10 Minuten für alle“ aktiviert ist."],
  ["未收到查找状态，请刷新设备。收件仍在监听。","No discovery status yet. Refresh devices. This PC is still listening for incoming files.","Sin respuesta de búsqueda. Actualiza los dispositivos. La recepción sigue activa.","Aucun état de recherche reçu. Actualisez les appareils. La réception reste active.","検索状態を取得できません。デバイスを更新してください。受信待機は継続中です。","검색 상태를 받지 못했습니다. 기기를 새로 고치세요. 수신 대기는 유지됩니다.","Suchstatus fehlt. Geräte aktualisieren. Der Empfang bleibt aktiv."],
  ["未发现可接收的设备。请解锁 iPhone，打开“隔空投送”。", "No receivers found. Unlock your iPhone and open AirDrop.", "No se encontraron dispositivos. Desbloquea el iPhone y abre AirDrop.", "Aucun appareil disponible. Déverrouillez votre iPhone et ouvrez AirDrop.", "受信可能なデバイスが見つかりません。iPhone のロックを解除して AirDrop を開いてください。", "수신할 기기를 찾지 못했습니다. iPhone의 잠금을 해제하고 AirDrop을 여세요.", "Keine Empfänger gefunden. Entsperre dein iPhone und öffne AirDrop."],
  ["更换本机头像", "Change local avatar", "Cambiar avatar local", "Changer l’avatar local", "自分のアイコンを変更", "내 프로필 사진 변경", "Lokales Bild ändern"],
  ["接收目录", "Save files to", "Carpeta de destino", "Dossier de réception", "保存先", "저장 위치", "Speicherort"],
  ["设定文件夹", "Set folder", "Establecer carpeta", "Définir le dossier", "フォルダーを設定", "폴더 설정", "Ordner festlegen"],
  ["取消免确认", "Ask again", "Volver a preguntar", "Redemander", "毎回確認する", "다시 확인하기", "Wieder nachfragen"],
  ["附近的设备", "Nearby devices", "Dispositivos cercanos", "Appareils à proximité", "近くのデバイス", "주변 기기", "Geräte in der Nähe"],
  ["将文件拖到这里，或点击选择文件", "Drop files here or choose files below.", "Arrastra archivos aquí o selecciónalos abajo.", "Déposez des fichiers ici ou sélectionnez-les ci-dessous.", "ここにファイルをドロップするか、下から選択してください。", "파일을 여기에 끌어 놓거나 아래에서 선택하세요.", "Dateien hier ablegen oder unten auswählen."],
  ["选择文件", "Choose files", "Elegir archivos", "Choisir des fichiers", "ファイルを選択", "파일 선택", "Dateien auswählen"],
  ["取消选择", "Clear selection", "Borrar selección", "Effacer la sélection", "選択を解除", "선택 해제", "Auswahl aufheben"],
  ["本次接收期间记住此设备", "Remember this device for this session", "Recordar este dispositivo durante esta sesión", "Mémoriser cet appareil pour cette session", "このセッション中はこのデバイスを記憶", "이번 세션 동안 이 기기 기억", "Gerät für diese Sitzung merken"],
  ["按地址、名称和型号匹配，无法验证身份。仅在可信环境中免确认收件。", "Only the address, name and model are matched. Identity cannot be verified. Only allow automatic reception in trusted surroundings.", "Solo se comparan dirección, nombre y modelo. No se verifica la identidad. Acepta automáticamente solo en entornos de confianza.", "Seuls l’adresse, le nom et le modèle sont comparés. L’identité reste inconnue. N’acceptez automatiquement que dans un environnement sûr.", "アドレス、名前、機種だけを照合します。本人確認はできません。信頼できる環境でのみ自動受信してください。", "주소, 이름, 모델만 비교하며 신원은 확인할 수 없습니다. 신뢰할 수 있는 환경에서만 자동 수신하세요.", "Nur Adresse, Name und Modell werden verglichen. Die Identität bleibt ungeprüft. Automatischen Empfang nur in vertrauenswürdiger Umgebung zulassen."],
  ["点击右侧隔空投送图标设置接收目录，或将文件拖到图标上发送。", "Click the AirDrop icon on the right to choose a folder, or drag files onto it to send.", "Pulsa el icono de AirDrop a la derecha para elegir una carpeta o arrastra archivos al icono para enviarlos.", "Cliquez sur l’icône AirDrop à droite pour choisir un dossier ou déposez-y des fichiers à envoyer.", "右の AirDrop アイコンをクリックして保存先を選択するか、ファイルをドロップして送信します。", "오른쪽 AirDrop 아이콘을 눌러 저장 폴더를 선택하거나 아이콘으로 파일을 끌어 보내세요.", "Rechts auf das AirDrop-Symbol klicken, um einen Ordner zu wählen, oder Dateien zum Senden darauf ziehen."],
  ["请断开电脑的 Wi-Fi 连接，保持无线网卡启用。", "Disconnect Wi-Fi on this PC but leave the adapter enabled.", "Desconecta la red Wi-Fi sin desactivar el adaptador.", "Déconnectez le Wi-Fi du PC sans désactiver la carte.", "無線アダプターは有効のまま、PC の Wi-Fi 接続を切ってください。", "무선 어댑터를 켠 채 PC의 Wi-Fi 연결을 끊으세요.", "WLAN trennen und den Adapter aktiviert lassen."],
  ["项目数量", "Items", "Elementos", "Éléments", "項目数", "항목 수", "Anzahl"],
  ["等待对方接受", "Waiting for acceptance", "Esperando aceptación", "En attente de confirmation", "承認待ち", "수락 대기 중", "Warten auf Annahme"],
  ["正在发送", "Sending", "Enviando", "Envoi en cours", "送信中", "보내는 중", "Senden"],
  ["正在接收", "Receiving", "Recibiendo", "Réception", "受信中", "받는 중", "Empfangen"],
  ["发送完成", "Sent", "Enviado", "Envoi terminé", "送信完了", "전송 완료", "Gesendet"],
  ["传输未完成", "Transfer incomplete", "Transferencia incompleta", "Transfert incomplet", "転送未完了", "전송 미완료", "Übertragung unvollständig"],
  ["请先启用隔空投送并开始接收。", "Enable AirDrop and start the receiver first.", "Activa AirDrop e inicia la recepción.", "Activez AirDrop et démarrez la réception.", "AirDrop を有効にし、受信を開始してください。", "AirDrop을 켜고 수신을 시작하세요.", "AirDrop aktivieren und Empfang starten."],
  ["正在查找附近公开的设备…", "Looking for nearby discoverable devices…", "Buscando dispositivos visibles…", "Recherche d’appareils visibles à proximité…", "近くの検出可能なデバイスを検索中…", "주변의 검색 가능한 기기 찾는 중…", "Sichtbare Geräte werden gesucht…"],
  ["点击设备发送所选文件", "Select a device to send the files.", "Elige un dispositivo para enviar los archivos.", "Sélectionnez un appareil pour envoyer les fichiers.", "送信先のデバイスを選択してください。", "파일을 보낼 기기를 선택하세요.", "Zum Senden ein Gerät auswählen."],
  ["隔空投送暂不可用", "AirDrop is unavailable", "AirDrop no está disponible", "AirDrop indisponible", "AirDrop を使用できません", "AirDrop 사용 불가", "AirDrop nicht verfügbar"],
  ["无法更改接收目录", "Could not change the receiving folder", "No se pudo cambiar la carpeta", "Impossible de changer de dossier", "保存先を変更できません", "저장 폴더 변경 실패", "Ordnerwechsel fehlgeschlagen"],
  ["请选择不超过 12 MB 的 JPG、PNG 或 WebP 图片。", "Choose a JPG, PNG or WebP image up to 12 MB.", "Elige una imagen JPG, PNG o WebP de hasta 12 MB.", "Sélectionnez une image JPG, PNG ou WebP de 12 Mo maximum.", "12 MB 以下の JPG、PNG、WebP 画像を選択してください。", "12 MB 이하의 JPG, PNG 또는 WebP 이미지를 선택하세요.", "JPG, PNG oder WebP bis 12 MB auswählen."],
  ["请选择 1 到 100 个本地文件", "Choose 1 to 100 local files", "Elige de 1 a 100 archivos locales", "Choisissez 1 à 100 fichiers locaux", "ローカルファイルを 1～100 個選択してください", "로컬 파일 1~100개를 선택하세요", "1 bis 100 lokale Dateien auswählen"],
  ["无法发送，请重新选择设备或文件。", "Could not send. Select the device or files again.", "No se pudo enviar. Vuelve a elegir el dispositivo o los archivos.", "Envoi impossible. Sélectionnez à nouveau l’appareil ou les fichiers.", "送信できません。デバイスまたはファイルを選び直してください。", "전송할 수 없습니다. 기기 또는 파일을 다시 선택하세요.", "Senden fehlgeschlagen. Gerät oder Dateien erneut auswählen."],
  ["请点击“选择文件”添加文件。", "Use Choose files to add files.", "Usa «Elegir archivos» para añadir archivos.", "Utilisez « Choisir des fichiers ».", "「ファイルを選択」をお使いください。", "파일 선택 버튼을 사용하세요.", "Zum Hinzufügen „Dateien auswählen“ verwenden."],
  ["隔空投送", "AirDrop", "AirDrop", "AirDrop", "AirDrop", "AirDrop", "AirDrop"],
  ["打开接收文件夹", "Open receiving folder", "Abrir carpeta de recepción", "Ouvrir le dossier de réception", "受信フォルダーを開く", "수신 폴더 열기", "Empfangsordner öffnen"],
  ["无法打开接收文件夹", "Could not open the receiving folder", "No se pudo abrir la carpeta de recepción", "Impossible d’ouvrir le dossier de réception", "受信フォルダーを開けません", "수신 폴더를 열 수 없습니다", "Empfangsordner konnte nicht geöffnet werden"],
  ["最近收到", "Last received", "Última recepción", "Dernière réception", "最近受信した項目", "최근 수신", "Zuletzt empfangen"],
["启用隔空投送","Enable AirDrop","Activar AirDrop","Activer AirDrop","AirDrop を有効にする","AirDrop 활성화","AirDrop aktivieren"],
["缺少隔空投送引擎，投屏继续运行。","AirDrop engine missing. Mirroring continues.","Falta el motor AirDrop. La duplicación continúa.","Moteur AirDrop absent. La recopie continue.","AirDrop エンジンがありません。ミラーリングは続行します。","AirDrop 엔진 없음. 미러링은 계속됩니다.","AirDrop fehlt. Spiegelung läuft weiter."],
["隔空投送网卡服务未就绪，投屏继续运行。","AirDrop radio service unavailable. Mirroring continues.","Servicio AirDrop no disponible. La duplicación continúa.","Service AirDrop indisponible. La recopie continue.","AirDrop サービス未準備。ミラーリングは継続します。","AirDrop 서비스 미준비. 미러링은 계속됩니다.","AirDrop-Dienst nicht bereit. Spiegelung läuft weiter."],
["请使用有线网络投屏，并保持兼容的无线网卡空闲。","Use Ethernet and leave the supported Wi-Fi adapter idle.","Usa Ethernet y deja libre el adaptador Wi-Fi compatible.","Utilisez Ethernet et laissez l’adaptateur Wi-Fi compatible libre.","有線 LAN を使い、対応する Wi-Fi アダプターを空けてください。","유선 LAN을 사용하고 지원되는 Wi-Fi 어댑터를 비워 두세요.","Ethernet verwenden und kompatiblen WLAN-Adapter freihalten."],
["等待 AWDL 网络接口","Waiting for AWDL","Esperando AWDL","En attente d’AWDL","AWDL 接続待ち","AWDL 대기 중","Warten auf AWDL"],
["正在监听隔空投送","Listening for AirDrop","Esperando AirDrop","AirDrop en écoute","AirDrop 受信待機中","AirDrop 수신 대기 중","AirDrop empfangsbereit"],
["文件已保存","Files saved","Archivos guardados","Fichiers enregistrés","保存しました","저장됨","Gespeichert"],
["接受","Accept","Aceptar","Accepter","受け入れる","수락","Annehmen"],
["拒绝","Decline","Rechazar","Refuser","辞退","거절","Ablehnen"],
["隔空投送启动失败","AirDrop could not start","Error al iniciar AirDrop","Échec du démarrage AirDrop","AirDrop 起動失敗","AirDrop 시작 실패","AirDrop-Start fehlgeschlagen"],

  ["无法读取硬件解码器列表。", "Could not read the hardware decoder list.", "No se pudo leer la lista de decodificadores de hardware.", "Impossible de lire la liste des décodeurs matériels.", "ハードウェアデコーダーの一覧を取得できませんでした。", "하드웨어 디코더 목록을 읽을 수 없습니다.", "Die Hardwaredecoderliste konnte nicht gelesen werden."],
  ["无法读取 Windows 播放设备列表。", "Could not read the Windows playback device list.", "No se pudo leer la lista de dispositivos de reproducción de Windows.", "Impossible de lire la liste des périphériques de lecture Windows.", "Windows の再生デバイス一覧を取得できませんでした。", "Windows 재생 장치 목록을 읽을 수 없습니다.", "Die Liste der Windows-Wiedergabegeräte konnte nicht gelesen werden."],

  ["自适应圆角", "Adaptive corners", "Esquinas adaptativas", "Coins adaptatifs", "自動で角丸を調整", "자동 모서리 조정", "Adaptive Rundung"],
  ["请在「{menu}」中更换设备。", "Choose another device under {menu}.", "Elige otro dispositivo en {menu}.", "Choisissez un autre périphérique dans {menu}.", "「{menu}」で別のデバイスを選択してください。", "「{menu}」에서 다른 장치를 선택하세요.", "Wählen Sie unter {menu} ein anderes Gerät."],
  ["{setting}已设置为{value}", "{setting} set to {value}", "{setting}: {value}", "{setting} : {value}", "{setting}を「{value}」に設定しました", "{setting}: {value}(으)로 설정됨", "{setting} wurde auf {value} eingestellt"],
  ["已开启", "On", "Activado", "Activé", "オン", "켜짐", "Ein"],
  ["已关闭", "Off", "Desactivado", "Désactivé", "オフ", "꺼짐", "Aus"],
  ["投屏服务已停止", "Mirroring service stopped", "Servicio de duplicación detenido", "Service de recopie arrêté", "ミラーリングサービスを停止しました", "미러링 서비스가 중지되었습니다", "Bildschirmspiegelung beendet"],
  ["附加选项", "Additional options", "Opciones adicionales", "Options supplémentaires", "追加オプション", "추가 옵션", "Weitere Optionen"],
  ["投屏画面窗口圆角", "Mirroring window corners", "Esquinas de la ventana de duplicación", "Coins de la fenêtre de recopie", "ミラーリングウィンドウの角丸", "미러링 창 모서리", "Fensterecken der Bildschirmspiegelung"],
  ["投屏画面使用默认圆角", "Use default corners", "Usar esquinas predeterminadas", "Utiliser les coins par défaut", "標準の角丸を使用", "기본 모서리 사용", "Standardrundung verwenden"],
  ["投屏画面使用 iPhone 圆角", "Use iPhone-style corners", "Usar esquinas estilo iPhone", "Utiliser les coins style iPhone", "iPhone風の角丸を使用", "iPhone 스타일 모서리 사용", "Rundung im iPhone-Stil verwenden"],
  ['上次选择的设备当前不可用', 'Previously selected device is unavailable', 'El dispositivo seleccionado anteriormente no está disponible', 'Le périphérique précédemment sélectionné est indisponible', '前回選択したデバイスは現在使用できません', '이전에 선택한 장치를 사용할 수 없습니다', 'Das zuvor ausgewählte Gerät ist nicht verfügbar'],
  ['设备列表读取失败，请重试。', 'Could not load devices. Please try again.', 'No se pudieron cargar los dispositivos. Inténtelo de nuevo.', 'Impossible de charger les périphériques. Réessayez.', 'デバイスを読み込めませんでした。もう一度お試しください。', '장치를 불러오지 못했습니다. 다시 시도해 주세요.', 'Geräte konnten nicht geladen werden. Bitte erneut versuchen.'],
  [
    "苹果投屏",
    "Apple Cast",
    "Apple Cast",
    "Apple Cast",
    "Apple Cast",
    "Apple Cast",
    "Apple Cast"
  ],
  [
    "在 Windows 上接收 iPhone、iPad 和 Mac 的屏幕镜像。",
    "Mirror iPhone, iPad and Mac screens on Windows.",
    "Duplique la pantalla del iPhone, iPad y Mac en Windows.",
    "Recopiez l’écran de votre iPhone, iPad ou Mac sur Windows.",
    "iPhone、iPad、Mac の画面を Windows に映します。",
    "Windows에서 iPhone, iPad 및 Mac 화면을 미러링합니다.",
    "iPhone-, iPad- und Mac-Bildschirme auf Windows spiegeln."
  ],
  [
    "接收设备名称",
    "Receiver name",
    "Nombre del receptor",
    "Nom du récepteur",
    "受信機の名前",
    "수신기 이름",
    "Empfängername"
  ],
  [
    "接收模式",
    "Reception mode",
    "Modo de recepción",
    "Mode de réception",
    "受信モード",
    "수신 모드",
    "Empfangsmodus"
  ],
  [
    "实际接收模式",
    "Active mode",
    "Modo activo",
    "Mode actif",
    "現在のモード",
    "현재 모드",
    "Aktiver Modus"
  ],
  [
    "屏幕镜像",
    "Screen mirroring",
    "Duplicación de pantalla",
    "Recopie de l’écran",
    "画面ミラーリング",
    "화면 미러링",
    "Bildschirmspiegelung"
  ],
  [
    "无损音频 · ALAC",
    "Lossless audio · ALAC",
    "Audio sin pérdida · ALAC",
    "Audio sans perte · ALAC",
    "ロスレス音声 · ALAC",
    "무손실 오디오 · ALAC",
    "Verlustfreies Audio · ALAC"
  ],
  [
    "自适应",
    "Adaptive",
    "Adaptativo",
    "Adaptatif",
    "自動切替",
    "자동 전환",
    "Automatisch"
  ],
  [
    "将 iPhone、iPad 或 Mac 的画面和声音投到电脑。",
    "Mirror your Apple device with sound.",
    "Duplique su dispositivo Apple con sonido.",
    "Recopiez votre appareil Apple avec le son.",
    "Apple デバイスの画面と音声を転送します。",
    "Apple 기기의 화면과 소리를 전송합니다.",
    "Apple-Gerät mit Ton spiegeln."
  ],
  [
    "从 AirPlay 音频菜单连接，接收 ALAC 无损音频，仅播放声音。",
    "Connect from the AirPlay audio menu for lossless ALAC playback.",
    "Conéctese desde el menú AirPlay para reproducir ALAC sin pérdida.",
    "Connectez-vous via le menu audio AirPlay pour écouter en ALAC sans perte.",
    "AirPlay のオーディオメニューから ALAC で再生します。",
    "AirPlay 오디오 메뉴에서 무손실 ALAC으로 재생합니다.",
    "Über das AirPlay-Audiomenü verlustfreies ALAC wiedergeben."
  ],
  [
    "自动适应您Apple设备的屏幕镜像或者无损音频模式",
    "Automatically detect mirroring or lossless audio from your Apple device.",
    "Detecta automáticamente la duplicación o el audio sin pérdida del dispositivo Apple.",
    "Détecte automatiquement la recopie d’écran ou l’audio sans perte de votre appareil Apple.",
    "Apple デバイスの画面ミラーリングまたはロスレス音声を自動検出します。",
    "Apple 기기의 화면 미러링 또는 무손실 오디오를 자동으로 감지합니다.",
    "Bildschirmspiegelung oder verlustfreies Audio automatisch erkennen."
  ],
  [
    "投屏画质",
    "Mirroring quality",
    "Calidad de duplicación",
    "Qualité de la recopie",
    "ミラーリング画質",
    "미러링 화질",
    "Spiegelungsqualität"
  ],
  [
    "硬件加速",
    "Hardware acceleration",
    "Aceleración por hardware",
    "Accélération matérielle",
    "ハードウェアアクセラレーション",
    "하드웨어 가속",
    "Hardwarebeschleunigung"
  ],
  [
    "视频解码设备",
    "Video decoder",
    "Decodificador de video",
    "Décodeur vidéo",
    "映像デコーダー",
    "비디오 디코더",
    "Videodecoder"
  ],
  [
    "声音输出",
    "Audio output",
    "Salida de audio",
    "Sortie audio",
    "音声出力",
    "오디오 출력",
    "Audioausgabe"
  ],
  [
    "播放设备",
    "Playback device",
    "Dispositivo de reproducción",
    "Périphérique de lecture",
    "再生デバイス",
    "재생 장치",
    "Wiedergabegerät"
  ],
  [
    "刷新设备",
    "Refresh devices",
    "Actualizar dispositivos",
    "Actualiser les appareils",
    "デバイスを更新",
    "장치 새로 고침",
    "Geräte aktualisieren"
  ],
  [
    "声音兼容模式",
    "Audio compatibility mode",
    "Modo de compatibilidad de audio",
    "Mode de compatibilité audio",
    "音声互換モード",
    "오디오 호환 모드",
    "Audio-Kompatibilitätsmodus"
  ],
  [
    "界面语言",
    "Interface language",
    "Idioma de la interfaz",
    "Langue de l’interface",
    "表示言語",
    "인터페이스 언어",
    "Anzeigesprache"
  ],
  [
    "开始接收",
    "Start receiving",
    "Iniciar recepción",
    "Démarrer la réception",
    "受信を開始",
    "수신 시작",
    "Empfang starten"
  ],
  [
    "停止接收",
    "Stop receiving",
    "Detener recepción",
    "Arrêter la réception",
    "受信を停止",
    "수신 중지",
    "Empfang stoppen"
  ],
  [
    "连接设备",
    "Connect a device",
    "Conectar un dispositivo",
    "Connecter un appareil",
    "デバイスを接続",
    "기기 연결",
    "Gerät verbinden"
  ],
  [
    "（让电脑和苹果设备连到同一局域网）",
    " (same network required)",
    " (misma red)",
    " (même réseau)",
    "（同じネットワーク）",
    " (같은 네트워크 사용)",
    " (gleiches Netzwerk)"
  ],
  [
    "接收日志",
    "Receiver log",
    "Registro de recepción",
    "Journal de réception",
    "受信ログ",
    "수신 로그",
    "Empfangsprotokoll"
  ],
  [
    "复制日志",
    "Copy log",
    "Copiar registro",
    "Copier le journal",
    "ログをコピー",
    "로그 복사",
    "Protokoll kopieren"
  ],
  [
    "暂无日志",
    "No log entries",
    "Sin registros",
    "Aucun journal",
    "ログなし",
    "로그 없음",
    "Keine Einträge"
  ],
  [
    "正在加载",
    "Loading",
    "Cargando",
    "Chargement",
    "読み込み中",
    "로드 중",
    "Wird geladen"
  ],
  [
    "未启动",
    "Not started",
    "Sin iniciar",
    "Non démarré",
    "停止中",
    "시작 전",
    "Nicht gestartet"
  ],
  [
    "正在启动",
    "Starting",
    "Iniciando",
    "Démarrage",
    "起動中",
    "시작 중",
    "Startet"
  ],
  [
    "接收服务已启动",
    "Receiver running",
    "Receptor activo",
    "Récepteur actif",
    "受信中",
    "수신기 실행 중",
    "Empfänger läuft"
  ],
  [
    "正在停止",
    "Stopping",
    "Deteniendo",
    "Arrêt en cours",
    "停止処理中",
    "중지 중",
    "Wird beendet"
  ],
  [
    "引擎异常退出",
    "Engine stopped unexpectedly",
    "Fallo del motor",
    "Arrêt inattendu du moteur",
    "エンジン異常終了",
    "엔진 비정상 종료",
    "Engine unerwartet beendet"
  ],
  [
    "画面暂停 · 等待手机恢复",
    "Mirroring paused · waiting for device",
    "Duplicación en pausa",
    "Recopie en pause",
    "ミラーリング一時停止",
    "미러링 일시 중지",
    "Spiegelung pausiert"
  ],
  [
    "实际收到",
    "Received",
    "Recibido",
    "Reçu",
    "受信解像度",
    "수신 해상도",
    "Empfangen"
  ],
  [
    "本次接收编码",
    "Audio codec",
    "Códec de audio",
    "Codec audio",
    "音声コーデック",
    "오디오 코덱",
    "Audiocodec"
  ],
  [
    "取消",
    "Cancel",
    "Cancelar",
    "Annuler",
    "キャンセル",
    "취소",
    "Abbrechen"
  ],
  [
    "确定",
    "OK",
    "Aceptar",
    "OK",
    "OK",
    "확인",
    "OK"
  ],
  [
    "自动选择",
    "Auto select",
    "Selección automática",
    "Sélection automatique",
    "自動選択",
    "자동 선택",
    "Automatisch auswählen"
  ],
  [
    "自动 · GPU 优先",
    "Auto · prefer GPU",
    "Auto · priorizar GPU",
    "Auto · priorité au GPU",
    "自動 · GPU 優先",
    "자동 · GPU 우선",
    "Auto · GPU bevorzugen"
  ],
  [
    "CPU 多线程",
    "CPU multithreading",
    "CPU multihilo",
    "CPU multithread",
    "CPU マルチスレッド",
    "CPU 멀티스레드",
    "CPU-Multithreading"
  ],
  [
    "WASAPI · 系统默认设备",
    "WASAPI · system default",
    "WASAPI · predeterminado",
    "WASAPI · par défaut",
    "WASAPI · 既定のデバイス",
    "WASAPI · 시스템 기본",
    "WASAPI · Systemstandard"
  ],
  [
    "DirectSound · 兼容",
    "DirectSound · compatible",
    "DirectSound · compatible",
    "DirectSound · compatible",
    "DirectSound · 互換",
    "DirectSound · 호환",
    "DirectSound · kompatibel"
  ],
  [
    "正在读取设备…",
    "Detecting devices…",
    "Detectando dispositivos…",
    "Détection des appareils…",
    "デバイスを検出中…",
    "장치 검색 중…",
    "Geräte werden gesucht…"
  ],
  [
    "日志已复制",
    "Log copied",
    "Registro copiado",
    "Journal copié",
    "ログをコピーしました",
    "로그 복사 완료",
    "Protokoll kopiert"
  ],
  [
    "复制鹿包邮箱",
    "Copy FAWN’s email",
    "Copiar el correo de Cervatillo",
    "Copier l’adresse de Faon",
    "子鹿のメールをコピー",
    "아기 사슴의 이메일 복사",
    "E-Mail-Adresse von Rehkitz kopieren"
  ],
  [
    "1440p 和 2160p 需要发送端支持 HEVC。实际分辨率和帧率由苹果设备协商。",
    "1440p and 2160p require HEVC on the sender. Resolution and frame rate are negotiated.",
    "1440p y 2160p requieren HEVC. La resolución y los fotogramas se negocian.",
    "Le 1440p et le 2160p exigent HEVC. La résolution et la cadence sont négociées.",
    "1440p と 2160p には送信側の HEVC 対応が必要です。",
    "1440p 및 2160p는 송신 기기의 HEVC 지원이 필요합니다.",
    "1440p und 2160p erfordern HEVC. Auflösung und Bildrate werden ausgehandelt."
  ],
  [
    "无声时可启用兼容模式，音画同步可能受影响。",
    "Try compatibility mode if there is no sound. Sync may be affected.",
    "Pruebe el modo compatible si no hay sonido. Puede afectar a la sincronización.",
    "Essayez le mode de compatibilité en l’absence de son. La synchronisation peut être affectée.",
    "音が出ない場合は互換モードを試してください。",
    "소리가 나지 않으면 호환 모드를 시도해 보세요.",
    "Bei fehlendem Ton den Kompatibilitätsmodus versuchen. Die Synchronität kann sich ändern."
  ],
  [
    "屏幕镜像模式。在您的 Apple 设备控制中心打开「屏幕镜像」，选择「",
    "In Control Center on your Apple device, open Screen Mirroring and select “",
    "Abra Duplicar pantalla en el Centro de control y seleccione «",
    "Ouvrez Recopie de l’écran dans le Centre de contrôle et sélectionnez « ",
    "Apple デバイスのコントロールセンターで画面ミラーリングを開き、選択してください。「",
    "Apple 기기의 제어 센터에서 화면 미러링을 열고 선택하세요. 「",
    "Bildschirmsynchronisierung im Kontrollzentrum öffnen und „"
  ],
  [
    "无损音频模式。在您设备的 Apple Music 播放卡片最底部中央打开 AirPlay 菜单，选择「",
    "In Apple Music, open the AirPlay menu and select “",
    "Abra el menú AirPlay de Apple Music y seleccione «",
    "Ouvrez le menu AirPlay dans Apple Music et sélectionnez « ",
    "Apple Music で AirPlay メニューを開き、選択してください。「",
    "Apple Music에서 AirPlay 메뉴를 열고 선택하세요. 「",
    "Das AirPlay-Menü in Apple Music öffnen und „"
  ],
  [
    "」。",
    "”.",
    "».",
    " ».",
    "」。",
    "」。",
    "“ auswählen."
  ],
  [
    "1080p · 60 fps · 兼容",
    "1080p · 60 fps · compatible",
    "1080p · 60 fps · compatible",
    "1080p · 60 i/s · compatible",
    "1080p · 60 fps · 互換",
    "1080p · 60 fps · 호환",
    "1080p · 60 fps · kompatibel"
  ],
  [
    "确定关闭苹果投屏吗？关闭后，正在运行的接收服务也会停止。",
    "Close Apple Cast? Any active receiver service will stop.",
    "¿Cerrar Apple Cast? El servicio de recepción activo se detendrá.",
    "Fermer Apple Cast ? Le service de réception en cours sera arrêté.",
    "Apple Cast を終了しますか？実行中の受信サービスも停止します。",
    "Apple Cast를 종료할까요? 실행 중인 수신 서비스도 중지됩니다.",
    "Apple Cast schließen? Der laufende Empfangsdienst wird beendet."
  ],
  [
    "确定退出",
    "Exit",
    "Salir",
    "Quitter",
    "終了",
    "종료",
    "Beenden"
  ],
  [
    "苹果投屏已经在运行了。",
    "Apple Cast is already running.",
    "Apple Cast ya está en ejecución.",
    "Apple Cast est déjà en cours d’exécution.",
    "Apple Cast はすでに起動しています。",
    "Apple Cast가 이미 실행 중입니다.",
    "Apple Cast wird bereits ausgeführt."
  ],
  [
    "呜呜呜 (｡•́︿•̀｡)，鹿包讨饭饭的代码也被坏人干掉了～",
    "Sob… (｡•́︿•̀｡) Someone took out FAWN’s little treat button~",
    "Snif… (｡•́︿•̀｡) Alguien quitó el botoncito de los premios de Cervatillo~",
    "Snif… (｡•́︿•̀｡) Quelqu’un a fait disparaître le petit bouton à friandises de Faon~",
    "しくしく (｡•́︿•̀｡) 子鹿ちゃんのおやつボタンが消されちゃった〜",
    "훌쩍 (｡•́︿•̀｡) 누가 아기 사슴의 간식 버튼을 없애 버렸어요~",
    "Schnief… (｡•́︿•̀｡) Jemand hat Rehkitz’ Leckerli-Knopf entfernt~"
  ],
  [
    "鹿包难过地流下一滴泪。",
    "Poor little FAWN sheds one tiny tear.",
    "Cervatillo se puso triste y soltó una lagrimita.",
    "Le petit Faon, tout triste, verse une petite larme.",
    "子鹿ちゃん、かなしくて涙がぽろり。",
    "아기 사슴이 슬퍼서 눈물을 한 방울 뚝 흘렸어요.",
    "Das kleine Rehkitz ist traurig und verdrückt ein Tränchen."
  ],
  [
    "点击修复",
    "Repair",
    "Reparar",
    "Réparer",
    "修復",
    "복구",
    "Reparieren"
  ],
  [
    "正在恢复投喂功能…",
    "Restoring the support feature…",
    "Restaurando la función de apoyo…",
    "Restauration de la fonction de soutien…",
    "応援機能を復元しています…",
    "후원 기능 복원 중…",
    "Unterstützungsfunktion wird wiederhergestellt…"
  ],
  [
    "修复未完成。请确认项目目录可写，或从完整项目恢复投喂备份后重试。",
    "Repair failed. Check that the project folder is writable, or restore the backup from a complete copy and try again.",
    "La reparación falló. Compruebe los permisos de escritura o restaure la copia de seguridad y vuelva a intentarlo.",
    "Échec de la réparation. Vérifiez les droits d’écriture ou restaurez la sauvegarde, puis réessayez.",
    "修復できませんでした。書き込み権限を確認するか、完全なコピーからバックアップを復元して再試行してください。",
    "복구하지 못했습니다. 폴더 쓰기 권한을 확인하거나 백업을 복원한 뒤 다시 시도하세요.",
    "Reparatur fehlgeschlagen. Prüfen Sie die Schreibrechte oder stellen Sie die Sicherung wieder her und versuchen Sie es erneut."
  ],
  [
    "关闭提示",
    "Dismiss",
    "Cerrar aviso",
    "Fermer l’avis",
    "通知を閉じる",
    "알림 닫기",
    "Hinweis schließen"
  ],
  [
    "投喂鹿包",
    "Support FAWN",
    "Apoya a Cervatillo",
    "Soutenir Faon",
    "子鹿を応援",
    "아기 사슴 후원하기",
    "Rehkitz unterstützen"
  ],
  [
    "谢谢你愿意投喂鹿包～",
    "Thank you for supporting FAWN!",
    "¡Gracias por apoyar a Cervatillo!",
    "Merci de soutenir Faon !",
    "子鹿を応援してくれてありがとう〜",
    "아기 사슴을 응원해 줘서 고마워요~",
    "Danke, dass du Rehkitz unterstützt!"
  ],
  [
    "扫一扫下面任意一个码就可以啦",
    "Scan either QR code below.",
    "Escanea cualquiera de los códigos QR.",
    "Scanne l’un des codes QR ci-dessous.",
    "下のどちらかのQRコードを読み取ってね。",
    "아래 QR 코드 중 하나를 스캔해 주세요.",
    "Scanne einen der beiden QR-Codes."
  ],
  [
    "微信",
    "WeChat",
    "WeChat",
    "WeChat",
    "WeChat",
    "위챗",
    "WeChat"
  ],
  [
    "支付宝",
    "Alipay",
    "Alipay",
    "Alipay",
    "Alipay",
    "알리페이",
    "Alipay"
  ],
  [
    "正在读取收款码…",
    "Loading payment QR code…",
    "Cargando el código QR de pago…",
    "Chargement du code QR de paiement…",
    "お支払い用QRコードを読み込み中…",
    "결제 QR 코드 불러오는 중…",
    "Zahlungs-QR-Code wird geladen…"
  ],
  [
    "残忍拒绝",
    "Maybe next time",
    "Quizá la próxima vez",
    "Une prochaine fois",
    "また今度ね",
    "다음에 할게요",
    "Vielleicht nächstes Mal"
  ],
  [
    "已投喂",
    "I’ve sent my support",
    "Ya envié mi apoyo",
    "J’ai envoyé mon soutien",
    "応援したよ",
    "후원했어요",
    "Ich habe unterstützt"
  ],
  [
    "收到投喂啦！鹿包开心得转圈圈，谢谢你～ (*≧▽≦)ノ♥",
    "FAWN got your support and is twirling with joy. Thank you! (*≧▽≦)ノ♥",
    "¡Cervatillo recibió tu apoyo y da vueltas de alegría! ¡Gracias! (*≧▽≦)ノ♥",
    "Faon a reçu ton soutien et tourne de joie. Merci ! (*≧▽≦)ノ♥",
    "応援ありがとう！子鹿、うれしくてくるくる回っちゃう〜 (*≧▽≦)ノ♥",
    "아기 사슴이 후원을 받고 기뻐서 빙글빙글 돌아요. 고마워요~ (*≧▽≦)ノ♥",
    "Rehkitz hat deine Unterstützung bekommen und dreht sich vor Freude im Kreis. Danke! (*≧▽≦)ノ♥"
  ],
  [
    "呜呜…那鹿包下次再来讨饭饭～ (｡•́︿•̀｡)",
    "Aww… FAWN will come back for a treat next time. (｡•́︿•̀｡)",
    "Ay… Cervatillo volverá por un bocadito la próxima vez. (｡•́︿•̀｡)",
    "Oh… Faon reviendra pour une petite friandise une prochaine fois. (｡•́︿•̀｡)",
    "しくしく…子鹿、また今度おやつをもらいに来るね〜 (｡•́︿•̀｡)",
    "훌쩍… 아기 사슴은 다음에 간식 받으러 올게요~ (｡•́︿•̀｡)",
    "Och… Rehkitz kommt nächstes Mal wieder für ein Leckerli. (｡•́︿•̀｡)"
  ],
  [
    "꒰˶• ༝ •˶꒱ 主人，鹿包的邮箱已经复制好啦！快去给鹿包发邮件～",
    "꒰˶• ༝ •˶꒱ Master, FAWN’s email address is copied! Go send FAWN an email~",
    "꒰˶• ༝ •˶꒱ ¡Amo, ya copié el correo de Cervatillo! Ve a enviarle un correo a Cervatillo~",
    "꒰˶• ༝ •˶꒱ Maître, j’ai copié l’adresse de Faon ! Va vite lui envoyer un e-mail~",
    "꒰˶• ༝ •˶꒱ ご主人さま、子鹿ちゃんのメールアドレスをコピーしたよ！早く子鹿ちゃんにメールしてね〜",
    "꒰˶• ༝ •˶꒱ 주인님, 아기 사슴의 이메일 주소를 복사했어요! 얼른 아기 사슴에게 메일을 보내 주세요~",
    "꒰˶• ༝ •˶꒱ Meister, Rehkitz’ E-Mail-Adresse ist kopiert! Schreib Rehkitz schnell eine E-Mail~"
  ],
  [
    "没能复制邮箱，请手动复制 svip1321@gmail.com。",
    "Could not copy the email. Copy svip1321@gmail.com manually.",
    "No se pudo copiar el correo. Copia svip1321@gmail.com manualmente.",
    "Impossible de copier l’adresse. Copie manuellement svip1321@gmail.com.",
    "コピーできなかったよ。svip1321@gmail.com を手動でコピーしてね。",
    "이메일을 복사하지 못했어요. svip1321@gmail.com을 직접 복사해 주세요.",
    "Die Adresse konnte nicht kopiert werden. Kopiere svip1321@gmail.com von Hand."
  ],
  [
    "投喂鹿包 ♥",
    "Support FAWN ♥",
    "Apoya a Cervatillo ♥",
    "Soutenir Faon ♥",
    "子鹿を応援 ♥",
    "아기 사슴 후원하기 ♥",
    "Rehkitz unterstützen ♥"
  ],
  [
    "修改已保存，将在下次开始接收时生效。",
    "Changes saved. They’ll take effect the next time you start receiving.",
    "Cambios guardados. Se aplicarán la próxima vez que inicies la recepción.",
    "Modifications enregistrées. Elles s’appliqueront au prochain démarrage de la réception.",
    "変更を保存しました。次回の受信開始時に反映されます。",
    "변경 사항을 저장했습니다. 다음 수신 시작 시 적용됩니다.",
    "Änderungen gespeichert. Sie gelten beim nächsten Start des Empfangs."
  ],
  [
    "主题颜色",
    "Theme",
    "Tema",
    "Thème",
    "テーマ",
    "테마",
    "Design"
  ],
  [
    "深色",
    "Dark",
    "Oscuro",
    "Sombre",
    "ダーク",
    "어두운 테마",
    "Dunkel"
  ],
  [
    "浅色",
    "Light",
    "Claro",
    "Clair",
    "ライト",
    "밝은 테마",
    "Hell"
  ],
  [
    "Copyright © 2026 粗糙的鹿包 · All Rights Reserved",
    "Copyright © 2026 Clumsy FAWN · All Rights Reserved",
    "Copyright © 2026 Cervatillo torpe · Todos los derechos reservados",
    "Copyright © 2026 Faon maladroit · Tous droits réservés",
    "Copyright © 2026 どじな子鹿 · 無断転載禁止",
    "Copyright © 2026 서툰 아기 사슴 · 모든 권리 보유",
    "Copyright © 2026 Tollpatschiges Rehkitz · Alle Rechte vorbehalten"
  ]
];
const diagnosticRows = [
  [
    "GPU 加速：已生效",
    "GPU acceleration: active",
    "GPU activa",
    "GPU active",
    "GPU アクセラレーション：有効",
    "GPU 가속: 활성",
    "GPU-Beschleunigung: aktiv"
  ],
  [
    "GPU 加速：未启用",
    "GPU acceleration: off",
    "GPU desactivada",
    "GPU désactivé",
    "GPU アクセラレーション：無効",
    "GPU 가속: 꺼짐",
    "GPU-Beschleunigung: aus"
  ],
  [
    "GPU 加速：等待实际画面确认",
    "GPU acceleration: waiting for video",
    "GPU: esperando video",
    "GPU : en attente de vidéo",
    "GPU：映像待ち",
    "GPU: 영상 대기 중",
    "GPU: wartet auf Video"
  ],
  [
    "仅音频模式",
    "audio only",
    "solo audio",
    "audio seul",
    "音声のみ",
    "오디오 전용",
    "nur Audio"
  ],
  [
    "型号待确认",
    "model unconfirmed",
    "modelo sin confirmar",
    "modèle à confirmer",
    "型番未確認",
    "모델 미확인",
    "Modell unbestätigt"
  ],
  [
    "使用 ",
    "using ",
    "en uso: ",
    "utilisés : ",
    "使用中：",
    "사용: ",
    "verwendet: "
  ],
  [
    "系统检测到 ",
    "detected: ",
    "detectadas: ",
    "détectés : ",
    "検出：",
    "감지: ",
    "erkannt: "
  ],
  [
    "待确认",
    "unconfirmed",
    "sin confirmar",
    "à confirmer",
    "未確認",
    "미확인",
    "unbestätigt"
  ],
  [
    " 块",
    "",
    " ",
    " ",
    " 台",
    " 개",
    ""
  ],
  [
    "视频解码：",
    "Video decoder: ",
    "Decodificador: ",
    "Décodeur vidéo : ",
    "映像デコーダー：",
    "비디오 디코더: ",
    "Videodecoder: "
  ],
  [
    "解码帧：",
    "Decoded frames: ",
    "Fotogramas decodificados: ",
    "Images décodées : ",
    "デコード済みフレーム：",
    "디코딩된 프레임: ",
    "Dekodierte Frames: "
  ],
  [
    "系统内存",
    "system memory",
    "memoria del sistema",
    "mémoire système",
    "システムメモリ",
    "시스템 메모리",
    "Systemspeicher"
  ],
  [
    "GPU 纹理",
    "GPU textures",
    "texturas GPU",
    "textures GPU",
    "GPU テクスチャ",
    "GPU 텍스처",
    "GPU-Texturen"
  ],
  [
    "渲染：",
    "Rendering: ",
    "Renderizado: ",
    "Rendu : ",
    "レンダリング：",
    "렌더링: ",
    "Rendering: "
  ],
  [
    "软件",
    "software",
    "software",
    "logiciel",
    "ソフトウェア",
    "소프트웨어",
    "Software"
  ],
  [
    "显卡独立显存容量 ",
    "dedicated VRAM: ",
    "VRAM dedicada: ",
    "VRAM dédiée : ",
    "専用 VRAM：",
    "전용 VRAM: ",
    "dedizierter VRAM: "
  ],
  [
    "共享系统内存",
    "shared system memory",
    "memoria compartida",
    "mémoire partagée",
    "共有システムメモリ",
    "공유 시스템 메모리",
    "gemeinsamer Systemspeicher"
  ],
  [
    "CPU：网络、音频解码",
    "CPU: networking, audio decoding",
    "CPU: red, decodificación de audio",
    "CPU : réseau, décodage audio",
    "CPU：ネットワーク、音声デコード",
    "CPU: 네트워크, 오디오 디코딩",
    "CPU: Netzwerk, Audiodekodierung"
  ],
  [
    "CPU：网络、音频",
    "CPU: networking, audio",
    "CPU: red, audio",
    "CPU : réseau, audio",
    "CPU：ネットワーク、音声",
    "CPU: 네트워크, 오디오",
    "CPU: Netzwerk, Audio"
  ],
  [
    "、视频软解",
    ", software video decoding",
    ", decodificación por software",
    ", décodage logiciel",
    "、ソフトウェア映像デコード",
    ", 소프트웨어 디코딩",
    ", Software-Videodekodierung"
  ],
  [
    "已请求 ",
    "Requested ",
    "Solicitado: ",
    "Demandé : ",
    "要求：",
    "요청: ",
    "Angefordert: "
  ],
  [
    "，音频输出 ",
    ", audio output: ",
    ", salida de audio: ",
    ", sortie audio : ",
    "、音声出力：",
    ", 오디오 출력: ",
    ", Audioausgabe: "
  ]
];

(() => {
  const select = document.getElementById('interface-language');
  const languages = Array.from(select.options, option => option.value);
  const terms = new Map(languageRows.map(row => [row[0], row]));
  const audioDeviceTypes = new Map([
    ['耳机', ['耳机', 'Headphones', 'Auriculares', 'Casque', 'ヘッドホン', '헤드폰', 'Kopfhörer']],
    ['扬声器', ['扬声器', 'Speakers', 'Altavoces', 'Haut-parleurs', 'スピーカー', '스피커', 'Lautsprecher']],
  ]);
  const originals = new WeakMap();
  const storageKey = 'apple-cast-language';
  let column = 0;
  try {
    const saved = localStorage.getItem(storageKey);
    if (languages.includes(saved)) select.value = saved;
  } catch {}

  function translate(source) {
    const key = source.trim();
    const row = terms.get(key);
    if (row) return source.replace(key, () => row[column]);
    for (const prefix of ['实际收到', '本次接收编码', 'CPU 多线程']) {
      if (source.startsWith(prefix + ' ')) return terms.get(prefix)[column] + source.slice(prefix.length);
    }
    return source;
  }

  function translateAudioDevice(source) {
    const match = /^(耳机|扬声器)(?=$|\s*[(（])/.exec(source);
    return match ? audioDeviceTypes.get(match[0])[column] + source.slice(match[0].length) : source;
  }

  function translateNode(node) {
    const parent = node.parentElement;
    if (!parent || parent.closest('script, style, selectedcontent, #interface-language, #device, #audio-device, [translate="no"]')) return;
    const deviceOption = parent.closest('option[data-device]');
    const audioOption = deviceOption?.closest('select')?.id === 'audio';
    const unavailable = deviceOption?.hasAttribute('data-unavailable');
    if (deviceOption && !audioOption && !unavailable) return;
    const previous = originals.get(node);
    const source = previous?.output === node.data ? previous.source : node.data;
    const hardware = parent.id === 'hardware-log';
    const requested = parent.classList.contains('log-line') && /^已请求 .*，音频输出 /.test(source);
    if (parent.classList.contains('log-line') && !hardware && !requested) return;
    let output = translate(source);
    if (audioOption && !unavailable) {
      output = translateAudioDevice(source);
    }
    if (column && hardware) {
      output = diagnosticRows.slice(0, -2).reduce((value, row) => value.replaceAll(row[0], row[column]), source);
      if (!['ja', 'ko'].includes(select.value))
        output = output.replaceAll('｜', ' | ').replaceAll('（', ' (').replaceAll('）', ')').replaceAll('，', ', ').replaceAll('GPU：', 'GPU: ').replace(/\s+\)/g, ')');
    } else if (column && requested) {
      const match = /^已请求 (.*?)，音频输出 (.*)$/.exec(source);
      const [lead, audio] = diagnosticRows.slice(-2);
      output = lead[column] + match[1] + audio[column] + translateAudioDevice(match[2]);
    }
    originals.set(node, { source, output });
    if (node.data !== output) node.data = output;
  }

  function translateTree(root) {
    if (root.nodeType === Node.TEXT_NODE) {
      translateNode(root);
      return;
    }
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) translateNode(walker.currentNode);
  }

  function syncSelectedLabel(control) {
    const label = control.querySelector(':scope > button > selectedcontent');
    const selected = control.selectedOptions[0];
    if (label && selected && label.textContent !== selected.textContent) {
      label.textContent = selected.textContent;
    }
  }

  function applyLanguage() {
    column = languages.indexOf(select.value);
    document.documentElement.lang = select.value;
    translateTree(document.body);
    document.querySelectorAll("select").forEach(syncSelectedLabel);
    document.title = translate('苹果投屏');
    syncNativeTitle();
    const mail = document.getElementById('credit-mail');
    if (mail) {
      const label = translate('复制鹿包邮箱');
      mail.title = label;
      mail.setAttribute('aria-label', label);
    }
  }

  window.translateAppleCastContent = translateTree;
  window.appleCastTranslate = translate;

  function syncNativeTitle() {
    window.pywebview?.api?.set_interface_title?.(document.title).catch(console.error);
  }

  window.addEventListener('pywebviewready', syncNativeTitle);
  select.addEventListener('change', () => {
    try { localStorage.setItem(storageKey, select.value); } catch {}
    applyLanguage();
  });
  applyLanguage();
  document.addEventListener('change', event => {
    if (event.target instanceof HTMLSelectElement) syncSelectedLabel(event.target);
  });

  new MutationObserver(records => {
    const changedSelects = new Set();
    for (const record of records) {
      const target = record.target.nodeType === Node.TEXT_NODE
        ? record.target.parentElement : record.target;
      if (target?.closest('selectedcontent')) continue;
      const control = target?.closest('select');
      if (control) changedSelects.add(control);
      if (record.type === 'characterData') translateNode(record.target);
      else for (const node of record.addedNodes) translateTree(node);
    }
    changedSelects.forEach(syncSelectedLabel);
  }).observe(document.body, { subtree: true, childList: true, characterData: true });
})();
