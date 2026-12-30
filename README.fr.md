<p align="center"><img src="apple_cast_logo_n.png" alt="Apple Cast" width="112"></p>

# Apple Cast · Recopie d’écran sans fil pour Windows

[简体中文](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

Récepteur AirPlay pour la recopie d’écran et l’audio sous Windows, avec transfert de fichiers AirDrop bidirectionnel, facultatif et expérimental.

> Version actuelle **v2.0.5** ; versions précédentes v2.0.3, v2.0.2 et v1.0.1 (anciennement v2026.12.04). [v2.0.5 Release](https://github.com/svip1321/Apple-Cast/releases/tag/v2.0.5)

### v2.0.5 · Correctif de compatibilité Windows 11 (2026-12-30)

- Corrige l’absence de réponse du clavier et de la souris dans certaines fenêtres visibles de Windows 11 en revenant sur la technique de fenêtre arrondie à couches susceptible de gêner les entrées et le focus. Les boutons et animations sont conservés.
- Rétablit la sortie du décodeur GStreamer après la reconnexion suivant la mise en veille de l’écran, corrige la couche de déplacement transparente qui masquait les commandes et utilise le curseur flèche normal. Le redimensionnement aux coins reste disponible.
- Détecte les versions 2.0.1–2.0.4 et le dossier existant, arrête les anciens processus et le service AirDrop facultatif avant le remplacement. Les données sont conservées, sans installation automatique de pilotes.
- La qualité, les paramètres de latence et les améliorations AirDrop sont inchangés. Le développeur signale 15 démarrages H.265, 6 H.264 et deux reprises simulées de 60 images chacune. Le MSI a réussi 67 tests de régression, six cycles locaux de service et 1 131 contrôles de fichiers ; la validation physique Windows 11/iPhone reste à confirmer.

### v2.0.3 · Fenêtres, AirPlay et AirDrop (2026-12-30)

- **Fenêtre :** empaquetage du `main.pyw` actuel avec Python, pywebview (WebView2) et le composant natif C++, sans changer HTML/CSS/JS. Des commandes personnalisées en haut à droite pour fermer, réduire, agrandir/restaurer, avec retour au survol, remplacent la barre de titre. Déplacement, redimensionnement, thèmes et DPI élevé conservés ; Windows 10 utilise un mode compatible.
- **AirPlay :** moteur UxPlay/GStreamer actuel et commandes natives de la fenêtre de projection mises à jour. Décodage CPU/GPU, 1080p/1440p/2160p, H.264/H.265, WASAPI et audio sans perte conservés. Démarrage/arrêt, réponse RTSP locale, énumération des périphériques et arrêt des processus vérifiés ; qualité et latence dépendent du matériel et du réseau.
- **AirDrop :** moteur NekoDrop conservé, avec corrections de la découverte continue, de l'actualisation, de la récupération BLE/liaison, des délais d'envoi/réception, des accusés tardifs, de l'annulation et du nettoyage des tâches. Pilotes/services optionnels configurés séparément ; le MSI ne les installe pas automatiquement. Compatibilité selon le matériel.
- **Installation et validation :** sept langues avec repli anglais, raccourcis Bureau et Démarrer, désinstallation, choix de répertoire et données utilisateur isolées. 31 interfaces, quatre cycles AirPlay et deux AirDrop locaux, 67 tests de régression dont des transferts bidirectionnels en boucle locale avec le moteur réel, et extraction exacte de 1 131 fichiers validés. L'audio/vidéo sans fil et AirDrop avec un iPhone physique restent à vérifier pour ce build.

> Les informations v2.0.3, v2.0.2 ci-dessous sont conservées à titre historique. Voir [structure du code](SOURCE.md) et [notes de compilation MSI](packaging/msi-v2.0.5/README.md) pour v2.0.5.

**Mise à jour d’installation 2.0.2 :** taille logique d’origine 1200×720 ; conversion DPI en pixels physiques sans modifier le layout WebView ni les proportions vidéo. Le MSI propose d’abord sept langues, présélectionne la langue système prise en charge ou l’anglais, modifiable manuellement. Raccourcis Bureau et Démarrer, `uninstall.exe` invoquant la désinstallation Windows Installer interactive et conservant les données individuelles. Pilotes AirDrop distincts ; alertes système/UAC et coins gérés par Windows.

Règle du chemin : sélectionner `C:\TEMP` installe dans `C:\TEMP\Apple Cast` ; si le dernier dossier se nomme déjà Apple Cast, il est utilisé sans duplication.

## 1. Nouveautés et améliorations

- Trois modes AirPlay (recopie, ALAC, adaptatif) ; résolution et codec négociés indiqués.
- AirDrop expérimental : découverte des appareils proches, sélection native et glisser-déposer, réception, envoi, progression, annulation et accusé de réception réel.
- Énumération et sélection des décodeurs GPU et des sorties WASAPI, actualisation et vérification de disponibilité.
- Sept langues, thèmes clair/sombre/système, menus animés, coins, mouvements élastiques et cartes de confirmation.
- Distribution en dossier et EXE autoextractible vérifié ; réglages locaux sauvegardés, gestion des processus, diagnostics et maintenance AirDrop indépendante.

AirPlay passe par le réseau, y compris avec Ethernet côté PC. Ce n’est pas de la recopie USB ni un contrôle du téléphone au clavier/souris. Pas de garantie de 120 i/s, latence nulle, contenu DRM ou compatibilité universelle.

## 2. Configuration requise

Windows 10/11 x64, .NET Framework 4.8, [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) ; pas besoin d’installer Python séparément pour le paquet. Tests AirPlay de base consignés : iOS 27 et Windows 10/11. Autres iOS, iPadOS et macOS non testés exhaustivement.

AirPlay normal : réseau local accessible entre les appareils, Ethernet ou Wi-Fi pour le PC, sans Bluetooth ni pilote AirDrop. Décodage Direct3D H.264/H.265 conseillé, CPU en secours. AirDrop expérimental : Windows x64 build 19041+, carte Ethernet PCI avec passerelle par défaut, carte WLAN PCIe/USB compatible et libre, capacité de diffusion BLE pour la découverte active. [NekoDrop v3.7.4](https://github.com/zheznanohana/nekodrop/releases/tag/v3.7.4).

## 3. Installation

1. Obtenir un paquet complet de confiance. Extraire la version dossier et démarrer `AppleCast.exe` avec `components/`, `runtime/`, `tools/`, `licenses/` et `data/` vide. Ne pas copier cet EXE seul ; `portable/` est facultatif.
2. Version fichier unique : copier seulement `win_exe/portable/AppleCast.exe`. Extraction et vérification au premier lancement dans `%LOCALAPPDATA%\Apple Cast\packages`, réutilisation de la version ; paramètres et identité dans `%LOCALAPPDATA%\Apple Cast\data`. Prévoir de l’espace ; après fermeture, supprimer éventuellement les versions inutilisées, garder data.
3. Si WebView2 manque, installer Evergreen x64 de Microsoft. Si Smart App Control bloque des composants, préférer une version signée de confiance ou l’avis de l’administrateur plutôt que désactiver les protections générales.
4. AirDrop n’est pas nécessaire pour AirPlay et requiert une configuration explicite distincte.

**MSI 2.0.5 :** exécuter l’installateur correspondant, choisir le chemin (par défaut C:\Program Files\Apple Cast), démarrer depuis le menu Démarrer et désinstaller dans Paramètres Windows. Données, journaux et cache WebView2 sous %LOCALAPPDATA%\Apple Cast\data. Pas d’installation automatique de pilote AirDrop ; voir section 7 et [guide MSI](INSTALL-MSI.md). Un test non signé n’est pas une certification Store.

## 4. Connexion pas à pas

| Mode | Appareil Apple | PC |
|---|---|---|
| Recopie d’écran | Centre de contrôle → Recopie d’écran → récepteur | Fenêtre vidéo avec audio |
| Audio sans perte · ALAC | Carte de musique → sortie AirPlay → récepteur | Audio seul, codec dans le journal |
| Adaptatif (défaut) | L’un des deux chemins | Attend les deux types de session |

Même LAN accessible. Saisir un nom reconnaissable (1–50 octets UTF-8, sans guillemets doubles, tiret initial ni barre oblique inverse finale). Sélectionner mode, qualité, décodeur et sortie ; démarrer la réception, autoriser uniquement les réseaux privés de confiance dans le pare-feu. Choisir le nom sur iPhone/iPad ; sur Mac essayer Centre de contrôle/sortie audio, compatibilité non exhaustive. Vérifier dimensions réelles, codec, GPU. Déconnecter l’émetteur pour attendre une nouvelle connexion. Pour modifier mode/qualité, arrêter, régler, redémarrer puis reconnecter. Fermer la fenêtre vidéo arrête la réception ; quitter le panneau demande confirmation. Une nouvelle instance déclenche un avis.

## 5. Qualité, son et fenêtre

| Option | Effet/demande |
|---|---|
| 1080p | 1920×1080 @ 60 i/s, compatibilité |
| 1440p (défaut) | 2560×1440 @ 60 i/s, HEVC demandé |
| 2160p | 3840×2160 @ 60 i/s, HEVC demandé |
| GPU automatique / choisi | Décodage matériel Direct3D disponible préféré |
| CPU multithread | Décodage logiciel |
| WASAPI (défaut) | Sortie par défaut ou détectée, option faible latence |
| DirectSound / Auto | Sorties de secours |
| Compatibilité audio | N’attend pas les horodatages ; possible désynchronisation |

Définition/fréquence réelles dépendent de la négociation, du codec, du réseau et du matériel. `ALAC 44100/16/2` indique Apple Lossless 44,1 kHz/16 bits/stéréo de cette session. L’audio de recopie peut être AAC-ELD, pas de garantie bit-perfect.

Panneau 1200×720, minimum 460×560. Fenêtre vidéo indépendante du moteur modifié avec fondu sur place et proportions. Glisser l’image pour déplacer, tirer l’intérieur des coins pour redimensionner proportionnellement, survoler le haut pour plein écran/restaurer, réduire et fermer. Coins par défaut, style iPhone ou adaptatifs si pris en charge. Orientation portrait/paysage selon vidéo, préférence de réduction de mouvement prise en compte.

## 6. Interface et personnalisation

Menus accordéon pour qualité, matériel, AirDrop, audio, langue, thème et options ; déroulement dans la zone visible. Sept langues : chinois simplifié, anglais, allemand, espagnol, français, japonais, coréen. Clair, sombre, système. Composition originale des cartes, textes, couleurs, icônes et interactions, courbes élastiques et transitions ; images clés confiées au moteur de rendu plutôt qu’à une boucle Python par image. Fluidité à mesurer. État matériel en tête du journal, notifications temporaires, confirmation modale ; cartes AirDrop, progression et annulation. Avatar local uniquement, pas de modification des contacts iPhone.

## 7. AirDrop expérimental : configuration et transfert

Laisser désactivé si inutile ; **AirPlay normal n’installe aucun pilote AirDrop**. Guide complet dans `runtime/airdrop/README.md` du paquet/source complet.

1. Brancher Ethernet, vérifier réseau, déconnecter les connexions Wi-Fi en laissant l’adaptateur compatible libre et activé ; activer Bluetooth PC et Wi-Fi/Bluetooth iPhone. Conserver le pilote WLAN original, ne pas écraser un NekoDrop existant ; consulter l’administrateur d’un appareil géré.
2. Arrêter réception → AirDrop → Vérifier et configurer (bouton du panneau) ou `tools/AirDrop.cmd`. Menu **3** vérification seule, **1** installer, **4** mettre à jour, **2** désinstaller, **0** quitter. Fermer Apple Cast et NekoDrop avant installation/mise à jour ; lire les changements, confirmer Y et UAC.
3. Ouvrir Apple Cast, activer AirDrop, démarrer la réception. Service à la demande ; arrêter rend l’adaptateur. Si incompatible, désactiver et utiliser AirPlay.
4. Recevoir : icône AirDrop ronde près de Connexion → choisir dossier (Bureau par défaut). iPhone, fichier/photo → Partager → AirDrop → PC ; vérifier l’expéditeur et accepter. Ouvrir dossier ; fichiers précédents non déplacés.
5. Envoyer : déverrouiller iPhone, si nécessaire Tout le monde pendant 10 minutes ; sélectionner/glisser 1–100 fichiers ordinaires, vérifier noms, choisir appareil réellement découvert, confirmer sur téléphone. Anneau = progrès réel, terminé seulement avec accusé ; fermer carte n’annule pas.
6. Actualiser devient Annuler l’envoi, uniquement requête sortante. Pas de renvoi automatique. Attente/connexion 60 s, téléversement sans progrès 45 s, accusé final 135 s, délai d’annulation 5 s. Vérifier fichiers reçus avant renvoi si accusé manquant.
7. Réception demande confirmation par défaut. Mémoriser appareil seulement pour la session après sauvegarde réussie, sur adresse locale/nom/modèle non authentifiés (usurpables). Réservé aux environnements de confiance ; oublier/déconnecter/arrêter efface la mémoire ; liens toujours confirmés.

L’installation ajoute NekoDropService, pilote et certificat de signature local ; contrôle SHA-256, règles pare-feu limitées aux IPv6 de liaison locale et ports moteur désignés. Une signature locale n’est pas celle du fabricant. Menu 2/Y : vérifier restitution adaptateur, retirer service/pilote/règles/certificat enregistrés ; fichiers reçus conservés. Anciens pilotes pas toujours restaurables entièrement. Ne jamais copier clés privées, identité ou certificats personnels d’un autre PC.

## 8. Dépannage

- Panneau ne démarre pas : vérifier x64, WebView2, paquet complet, diagnostic de démarrage.
- Récepteur invisible : réception démarrée, LAN accessible, isolation point d’accès/invités, mDNS et pare-feu privé.
- Noir/saccades : reconnecter, 1080p, CPU/autre GPU, HEVC, réseau et taille réellement négociée.
- Aucun son : sortie et volume, DirectSound/Auto/compatibilité. `first packet received` = paquets reçus ; `decoded PCM reached the output pipeline` = données décodées acheminées, sans preuve de lecture physique.
- Liste AirDrop vide : diffusion BLE, adaptateur libre, visibilité iPhone ; laisser Partager→AirDrop ouvert, choisir uniquement appareils détectés. BluetoothError(1) signifie radio indisponible à cet instant, pas panne matérielle certaine. Vérifier fichier avant renvoi si accusé absent.
- Signaler sous [Issues](https://github.com/svip1321/Apple-Cast/issues) : versions OS/émetteur, mode, GPU, réseau, audio, étapes et `data/receiver.log` anonymisé. Ne pas publier fichiers personnels, numéros de série, clés, certificats ni data complet.

## 9. Lancer/compiler à partir du code complet

CPython 64 bits 3.13/3.14/3.15 pour lancement source (3.15.2 recommandé), 3.15 pour build. Tcl/Tk, WebView2 et composants complets. Si dépôt public partiel, obtenir code complet et composants légalement redistribuables.

```bat
cd /d C:\Apple
py -3.15 -m pip install -r requirements.txt
tools\setup-engine.cmd
pyw -3.15 main.pyw
```

Réutiliser UxPlay/GStreamer compatible si disponible. MSYS2 UCRT64/GStreamer/mDNS ; base UxPlay 1.74 commit `fbd040e70e754e01fa7e6df810fecd08b6484ada`, moteur modifié `uxplay-animated.exe`. Build : Python 3.15 x64, compilateur C# .NET Framework 4.8 et composants complets, `build_win_exe.bat`. PyInstaller onedir et extracteur C# contrôlent moteur/manifeste AirDrop/licences/structure, produisent `win_exe/AppleCast.exe` et `win_exe/portable/AppleCast.exe`. Pour 2.0.2, `native_host/build_native.py` construit l’hôte C# WinForms WebView2 et le processus Python ; `tools/build_msi.py` et `tools/verify_msi.py` produisent/vérifient le MSI. Voir [guide MSI](INSTALL-MSI.md). Les commandes Python/EXE précédentes restent une référence pour l’ancien hôte.

## 10. Architecture

| Chemin | Rôle |
|---|---|
| `main.pyw` | Démarrage, instance unique |
| `apple_cast/app.py` | Hôte WebView2, pont fenêtre |
| `apple_cast/receiver.py`, `devices.py` | Réception/processus/réglages/journal/GPU/audio |
| `apple_cast/airdrop.py`, `drop_transfers.py` | Service, file d’attente et accusés |
| `apple_cast/web/` | HTML/CSS/JS, thème/langue/mouvement |
| `tools/`, `runtime/msys64/`, `runtime/source/` | Construction et moteur |
| `runtime/airdrop/` | Déploiement expérimental et licences |
| `data/` | Données et journaux locaux/profil WebView2 ; livrer vide |
| `build_win_exe.py`, `build_win_exe.bat` | Build |
| `AppleCast-LICENSE.txt` | Droits et notices |

2.0.1 utilise C# WinForms et WebView2 natif, ressources HTML/CSS/JS inchangées, pont asynchrone `native_host/bridge.js` et processus Python `AppleCastBackend.exe` sans pywebview/pythonnet, moteur UxPlay/GStreamer indépendant. Ancien hôte : pywebview 6.2.1. Pas de fréquence garantie. NekoDrop/AWDL est un chemin distinct, pas un mode AirPlay.

## 11. Création originale, propriété intellectuelle et brevets

Copyright © 2026 Clumsy Fawn (粗糙的鹿包 / svip1321). Contributions propres identifiées : hiérarchie visuelle, disposition, cartes, couleurs, textes et composition des interactions ; courbes élastiques et transitions menus/défilement/notifications ; contrôle des appareils/processus, sauvegarde des réglages et diagnostics ; fenêtre vidéo, coins et proportions adaptés du moteur GPL ; intégration AirDrop, état de file, annulation/temporisation/accusés et récupération ; extraction vérifiée, réemploi de version, contrôle/restauration des ressources originales. Aucune revendication sur protocoles, moteurs, pilotes, marques et symboles de tiers.

**Registre des brevets :** aucune demande, numéro de publication/brevet, juridiction, revendication ou situation juridique vérifiable n’est fournie. Pas de déclaration « brevet en instance », « accordé » ou exclusif. Cette liste décrit des réalisations, pas des droits de brevet. Si un justificatif officiel est fourni, inscrire titre, demandeur, pays, numéro, dates, statut et registre officiel.

## 12. Composants et licences

| Composant | Usage | Licence |
|---|---|---|
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay/moteur modifié | GPL v3 ou version ultérieure applicable |
| [GStreamer](https://gstreamer.freedesktop.org/) | Média/plugins | Par composant |
| [NekoDrop](https://github.com/zheznanohana/nekodrop) v3.7.4 | AirDrop expérimental | GPL-2.0 et licences individuelles |
| [pywebview](https://github.com/r0x0r/pywebview), [CPython](https://www.python.org/) | Ancien hôte, SDK de build et exécution Python | Licences respectives |
| [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) | Rendu | Conditions Microsoft |
| [MSYS2](https://www.msys2.org/), [PyInstaller](https://pyinstaller.org/) | Construction | Licences respectives |

AWDL, pilotes, firmware, GPUI : `runtime/airdrop/licenses/` et dossier `licenses/`. [Composants](https://github.com/svip1321/Apple-Cast/blob/main/COMPONENTS.md) et [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt). Redistribuer les binaires UxPlay modifiés avec notices et code source correspondant complet/scripts selon GPL. Licence originale n’annule pas les droits des licences tierces. Apple, AirPlay, AirDrop, iPhone, iPad, Mac sont des marques de leurs titulaires ; aucune affiliation, approbation ou parrainage officiel Apple Inc.

## 13. Auteur et assistance

[Clumsy Fawn (svip1321)](https://github.com/svip1321) · auteur; OpenAI Codex · assistance IA. [Projet](https://github.com/svip1321/Apple-Cast) · [Issues](https://github.com/svip1321/Apple-Cast/issues) · svip1321@gmail.com
