# 🎙️ Interface de Transcription Audio - Whisper

Interface graphique PySide6 pour transcrire des fichiers audio avec Whisper.

## Installation

1. Installez les dépendances :
```bash
pip install -r requirements.txt
```

2. Assurez-vous que FFmpeg est installé sur votre système

## Utilisation

### Lancement de l'application

```bash
python main.py
```

### Fonctionnalités

#### 1. Sélection du fichier audio
- Cliquez sur "📁 Sélectionner fichier audio"
- Supporte tous les formats audio courants (MP3, WAV, M4A, FLAC, OGG)

#### 2. Choix du modèle Whisper
- **Small** : Rapide, moins précis (recommandé pour débuter)
- **Medium** : Équilibre vitesse/précision
- **Large** : Très précis, plus lent

#### 3. Sélection des langues
Cochez les langues souhaitées :
- 🇫🇷 Français
- 🇬🇧 Anglais
- 🇪🇸 Espagnol

#### 4. Lancement de la transcription
- Cliquez sur "🚀 Lancer la transcription"
- Suivez la progression en temps réel
- L'interface reste réactive pendant le traitement

#### 5. Sauvegarde des fichiers SRT
- À la fin de la transcription, une boîte de dialogue s'ouvre
- Choisissez le dossier de sauvegarde
- Les fichiers SRT sont générés automatiquement :
  - `transcription_fr.srt`
  - `transcription_en.srt`
  - `transcription_es.srt`

## Interface

### Éléments principaux
- **Barre de progression** : Visualise l'avancement du processus
- **Zone de logs** : Affiche les messages détaillés
- **Contrôles désactivés** : Pendant la transcription pour éviter les conflits

### Thèmes
- Interface moderne avec thème sombre
- Design intuitif et épuré

## Formats audio supportés

Tous les formats supportés par FFmpeg :
- MP3, WAV, M4A, FLAC, OGG, AAC, etc.

## Performances

- **Small** : ~1x vitesse temps réel
- **Medium** : ~0.5x vitesse temps réel
- **Large** : ~0.25x vitesse temps réel

## Dépannage

### Erreur "ffmpeg not found"
Installez FFmpeg :
```bash
# Windows (Chocolatey)
choco install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg
```

### Interface qui ne se lance pas
Vérifiez que PySide6 est correctement installé :
```bash
python -c "import PySide6; print('PySide6 OK')"
```

### Problèmes de transcription
- Vérifiez que le fichier audio n'est pas corrompu
- Essayez un modèle plus petit si vous avez des problèmes de mémoire
- Fermez autres applications utilisant le GPU

## Architecture

L'application utilise :
- **PySide6** : Interface graphique
- **Whisper** : Modèle de transcription IA
- **Threading** : Traitement en arrière-plan
- **FFmpeg** : Préparation audio

## Licence

Ce projet utilise les modèles Whisper d'OpenAI sous licence MIT.