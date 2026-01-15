import sys
import os
import subprocess
import tempfile
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QPushButton, QComboBox, QProgressBar, QFileDialog,
                               QCheckBox, QTextEdit, QMessageBox, QFrame)
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QFont, QPalette, QColor, QTextCursor
import whisper


class TranscriptionWorker(QThread):
    """Thread pour gérer la transcription en arrière-plan"""
    progress_updated = Signal(int, str)  # Pourcentage, message
    finished_signal = Signal(dict)  # Résultats de transcription
    error_signal = Signal(str)

    def __init__(self, audio_path, model_name, languages):
        super().__init__()
        self.audio_path = audio_path
        self.model_name = model_name
        self.languages = languages

    def run(self):
        try:
            self.progress_updated.emit(10, "Préparation de l'audio...")

            # Préparation de l'audio (mono, 16kHz)
            clean_audio = os.path.join(tempfile.gettempdir(), "audio_clean.wav")
            ffmpeg_cmd = [
                "ffmpeg", "-y", "-i", self.audio_path,
                "-ac", "1", "-ar", "16000", clean_audio
            ]
            subprocess.run(ffmpeg_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            self.progress_updated.emit(30, f"Chargement du modèle {self.model_name}...")

            # Chargement du modèle
            model = whisper.load_model(self.model_name)

            results = {}
            total_languages = len(self.languages)
            progress_per_lang = 60 // total_languages

            for i, lang in enumerate(self.languages):
                progress = 30 + (i * progress_per_lang)
                self.progress_updated.emit(progress, f"Transcription en {lang.upper()}...")

                if lang.lower() == 'en':
                    # Pour l'anglais, traduction
                    result = model.transcribe(clean_audio, task="translate", fp16=False, verbose=False)
                else:
                    # Pour les autres langues, transcription normale
                    result = model.transcribe(clean_audio, language=lang, fp16=False, verbose=False)

                results[lang] = result["segments"]

            # Nettoyage
            if os.path.exists(clean_audio):
                os.remove(clean_audio)

            self.progress_updated.emit(100, "Transcription terminée!")
            self.finished_signal.emit(results)

        except Exception as e:
            self.error_signal.emit(str(e))


class SRTGenerator(QThread):
    """Thread pour générer et sauvegarder les fichiers SRT"""
    progress_updated = Signal(int, str)
    finished_signal = Signal()

    def __init__(self, results, languages, save_directory):
        super().__init__()
        self.results = results
        self.languages = languages
        self.save_directory = save_directory

    def format_time(self, seconds):
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds - int(seconds)) * 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    def write_srt(self, filename, segments):
        filepath = os.path.join(self.save_directory, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            for i, seg in enumerate(segments, 1):
                f.write(f"{i}\n")
                f.write(f"{self.format_time(seg['start'])} --> {self.format_time(seg['end'])}\n")
                f.write(seg["text"].strip() + "\n\n")

    def run(self):
        try:
            for i, lang in enumerate(self.languages):
                progress = (i * 100) // len(self.languages)
                self.progress_updated.emit(progress, f"Génération SRT {lang.upper()}...")

                filename = f"transcription_{lang}.srt"
                self.write_srt(filename, self.results[lang])

            self.progress_updated.emit(100, "Fichiers SRT sauvegardés!")
            self.finished_signal.emit()

        except Exception as e:
            self.progress_updated.emit(0, f"Erreur lors de la sauvegarde: {str(e)}")


class TranscriptionApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Transcription Audio - Whisper")
        self.setGeometry(100, 100, 600, 500)

        # Variables d'instance
        self.selected_file = None
        self.transcription_worker = None
        self.srt_generator = None
        self.transcription_results = None

        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)

        # Titre
        title_label = QLabel("🎙️ Transcription Audio avec Whisper")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # Séparateur
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        layout.addWidget(separator)

        # Sélection du fichier
        file_layout = QHBoxLayout()

        self.file_label = QLabel("Aucun fichier sélectionné")
        self.file_label.setStyleSheet("border: 1px solid #ccc; padding: 5px; border-radius: 3px;")
        file_layout.addWidget(self.file_label)

        self.select_file_btn = QPushButton("📁 Sélectionner fichier audio")
        self.select_file_btn.clicked.connect(self.select_file)
        self.select_file_btn.setMinimumWidth(200)
        file_layout.addWidget(self.select_file_btn)

        layout.addLayout(file_layout)

        # Sélection du modèle
        model_layout = QHBoxLayout()
        model_layout.addWidget(QLabel("Modèle Whisper:"))

        self.model_combo = QComboBox()
        self.model_combo.addItems(["small", "medium", "large"])
        self.model_combo.setCurrentText("medium")
        model_layout.addWidget(self.model_combo)

        model_layout.addStretch()
        layout.addLayout(model_layout)

        # Sélection des langues
        lang_layout = QVBoxLayout()
        lang_layout.addWidget(QLabel("Langues à transcrire:"))

        lang_check_layout = QHBoxLayout()

        self.fr_checkbox = QCheckBox("🇫🇷 Français")
        self.fr_checkbox.setChecked(True)
        lang_check_layout.addWidget(self.fr_checkbox)

        self.en_checkbox = QCheckBox("🇬🇧 Anglais")
        self.en_checkbox.setChecked(True)
        lang_check_layout.addWidget(self.en_checkbox)

        self.es_checkbox = QCheckBox("🇪🇸 Espagnol")
        lang_check_layout.addWidget(self.es_checkbox)

        lang_layout.addLayout(lang_check_layout)
        layout.addLayout(lang_layout)

        # Bouton de transcription
        self.transcribe_btn = QPushButton("🚀 Lancer la transcription")
        self.transcribe_btn.clicked.connect(self.start_transcription)
        self.transcribe_btn.setMinimumHeight(40)
        self.transcribe_btn.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(self.transcribe_btn)

        # Barre de progression
        progress_layout = QVBoxLayout()

        self.progress_label = QLabel("Prêt à transcrire")
        progress_layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)

        layout.addLayout(progress_layout)

        # Zone de logs
        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(150)
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)

    def select_file(self):
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getOpenFileName(
            self,
            "Sélectionner un fichier audio",
            "",
            "Fichiers audio (*.mp3 *.wav *.m4a *.flac *.ogg);;Tous les fichiers (*)"
        )

        if file_path:
            self.selected_file = file_path
            filename = os.path.basename(file_path)
            self.file_label.setText(f"📁 {filename}")
            self.log_message(f"Fichier sélectionné: {filename}")

    def start_transcription(self):
        if not self.selected_file:
            QMessageBox.warning(self, "Erreur", "Veuillez d'abord sélectionner un fichier audio.")
            return

        # Récupérer les langues sélectionnées
        selected_languages = []
        if self.fr_checkbox.isChecked():
            selected_languages.append("fr")
        if self.en_checkbox.isChecked():
            selected_languages.append("en")
        if self.es_checkbox.isChecked():
            selected_languages.append("es")

        if not selected_languages:
            QMessageBox.warning(self, "Erreur", "Veuillez sélectionner au moins une langue.")
            return

        # Désactiver le bouton pendant la transcription
        self.transcribe_btn.setEnabled(False)
        self.select_file_btn.setEnabled(False)
        self.model_combo.setEnabled(False)
        self.fr_checkbox.setEnabled(False)
        self.en_checkbox.setEnabled(False)
        self.es_checkbox.setEnabled(False)

        # Réinitialiser la progression
        self.progress_bar.setValue(0)
        self.progress_label.setText("Démarrage de la transcription...")

        # Lancer la transcription dans un thread
        model_name = self.model_combo.currentText()
        self.transcription_worker = TranscriptionWorker(self.selected_file, model_name, selected_languages)
        self.transcription_worker.progress_updated.connect(self.update_progress)
        self.transcription_worker.finished_signal.connect(self.transcription_finished)
        self.transcription_worker.error_signal.connect(self.transcription_error)
        self.transcription_worker.start()

    def update_progress(self, percentage, message):
        self.progress_bar.setValue(percentage)
        self.progress_label.setText(message)
        self.log_message(message)

    def transcription_finished(self, results):
        self.transcription_results = results
        self.progress_label.setText("Transcription terminée!")

        # Activer les contrôles
        self.transcribe_btn.setEnabled(True)
        self.select_file_btn.setEnabled(True)
        self.model_combo.setEnabled(True)
        self.fr_checkbox.setEnabled(True)
        self.en_checkbox.setEnabled(True)
        self.es_checkbox.setEnabled(True)

        # Demander où sauvegarder les fichiers SRT
        self.save_srt_files()

    def transcription_error(self, error_msg):
        QMessageBox.critical(self, "Erreur", f"Erreur lors de la transcription:\n{error_msg}")

        # Réactiver les contrôles
        self.transcribe_btn.setEnabled(True)
        self.select_file_btn.setEnabled(True)
        self.model_combo.setEnabled(True)
        self.fr_checkbox.setEnabled(True)
        self.en_checkbox.setEnabled(True)
        self.es_checkbox.setEnabled(True)

    def save_srt_files(self):
        save_dialog = QFileDialog()
        save_directory = save_dialog.getExistingDirectory(self, "Sélectionner le dossier de sauvegarde")

        if save_directory:
            # Récupérer les langues sélectionnées
            selected_languages = []
            if self.fr_checkbox.isChecked():
                selected_languages.append("fr")
            if self.en_checkbox.isChecked():
                selected_languages.append("en")
            if self.es_checkbox.isChecked():
                selected_languages.append("es")

            # Générer les fichiers SRT dans un thread
            self.srt_generator = SRTGenerator(self.transcription_results, selected_languages, save_directory)
            self.srt_generator.progress_updated.connect(self.update_progress)
            self.srt_generator.finished_signal.connect(self.srt_generation_finished)
            self.srt_generator.start()
        else:
            self.log_message("Sauvegarde annulée par l'utilisateur")

    def srt_generation_finished(self):
        self.log_message("✅ Tous les fichiers SRT ont été sauvegardés avec succès!")
        QMessageBox.information(self, "Succès", "Les fichiers SRT ont été sauvegardés avec succès!")

    def log_message(self, message):
        self.log_text.append(message)
        # Scroll to bottom
        cursor = self.log_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_text.setTextCursor(cursor)


def main():
    app = QApplication(sys.argv)

    # Style moderne
    app.setStyle('Fusion')

    # Palette sombre
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(53, 53, 53))
    palette.setColor(QPalette.WindowText, Qt.white)
    palette.setColor(QPalette.Base, QColor(25, 25, 25))
    palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
    palette.setColor(QPalette.ToolTipBase, Qt.white)
    palette.setColor(QPalette.ToolTipText, Qt.white)
    palette.setColor(QPalette.Text, Qt.white)
    palette.setColor(QPalette.Button, QColor(53, 53, 53))
    palette.setColor(QPalette.ButtonText, Qt.white)
    palette.setColor(QPalette.BrightText, Qt.red)
    palette.setColor(QPalette.Link, QColor(42, 130, 218))
    palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
    palette.setColor(QPalette.HighlightedText, Qt.black)
    app.setPalette(palette)

    window = TranscriptionApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
