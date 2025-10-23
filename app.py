
import argparse
import sqlite3
import os
from flask import Flask, render_template, request, redirect, url_for, g, jsonify
from google.cloud import translate_v2 as translate
from google.cloud import texttospeech

app = Flask(__name__)

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()

@app.route('/api/templates/<int:template_id>')
def get_template_data(template_id):
    db = get_db()
    sections = db.execute('SELECT * FROM template_sections WHERE template_id = ?', (template_id,)).fetchall()
    
    response = {'sections': []}
    for section in sections:
        phrases = db.execute('SELECT * FROM template_phrases WHERE section_id = ? ORDER BY position', (section['section_id'],)).fetchall()
        response['sections'].append({
            'section_name': section['section_name'],
            'phrases': [dict(phrase) for phrase in phrases]
        })
    return jsonify(response)

@app.route('/phrasebooks/new', methods=['GET', 'POST'])
def new_phrasebook():
    db = get_db()
    templates = db.execute('SELECT * FROM templates').fetchall()

    translate_client = translate.Client.from_service_account_json(app.config['SERVICE_ACCOUNT_FILE'])
    languages = translate_client.get_languages()

    if request.method == 'POST':
        phrasebook_name = request.form['phrasebook_name']
        language_code = request.form['language']
        template_id = request.form['template']

        db = get_db()
        cursor = db.execute('INSERT INTO phrasebooks (name, language_code) VALUES (?, ?)', (phrasebook_name, language_code))
        phrasebook_id = cursor.lastrowid

        translate_client = translate.Client.from_service_account_json(app.config['SERVICE_ACCOUNT_FILE'])
        tts_client = texttospeech.TextToSpeechClient.from_service_account_json(app.config['SERVICE_ACCOUNT_FILE'])

        # A simple list of non-latin languages for romanization
        non_latin_languages = ['zh', 'ja', 'ko', 'ru', 'el', 'ar', 'he', 'th', 'hi']

        template_sections = db.execute('SELECT * FROM template_sections WHERE template_id = ?', (template_id,)).fetchall()

        phrases = request.form.getlist('phrases[]')
        translations = request.form.getlist('translations[]')
        romanizations = request.form.getlist('romanizations[]')

        phrase_index = 0
        for section in template_sections:
            cursor = db.execute('INSERT INTO phrasebook_sections (phrasebook_id, name) VALUES (?, ?)', (phrasebook_id, section['section_name']))
            section_id = cursor.lastrowid

            template_phrases = db.execute('SELECT * FROM template_phrases WHERE section_id = ? ORDER BY position', (section['section_id'],)).fetchall()
            for i, template_phrase in enumerate(template_phrases):
                phrase = phrases[phrase_index]
                translation = translations[phrase_index]
                romanization = romanizations[phrase_index]

                if not translation:
                    translation_result = translate_client.translate(phrase, target_language=language_code)
                    translation = translation_result['translatedText']

                audio_path = None
                if translation:
                    synthesis_input = texttospeech.SynthesisInput(text=translation)
                    voice = texttospeech.VoiceSelectionParams(language_code=language_code, ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL)
                    audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
                    response = tts_client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)

                    audio_filename = f'{phrasebook_id}_{section_id}_{i}.mp3'
                    audio_filepath = os.path.join('audio', audio_filename)
                    full_audio_path = os.path.join(app.static_folder, audio_filepath)
                    
                    with open(full_audio_path, 'wb') as out:
                        out.write(response.audio_content)
                    audio_path = audio_filepath

                if language_code in non_latin_languages and not romanization:
                    # This is a placeholder for a proper romanization library
                    # For now, we'll just leave it blank
                    pass

                db.execute('INSERT INTO phrasebook_phrases (section_id, position, phrase, translation, romanized_translation, audio_path) VALUES (?, ?, ?, ?, ?, ?)',
                           (section_id, i, phrase, translation, romanization, audio_path))
                phrase_index += 1

        db.commit()
        return redirect(url_for('view_phrasebook', phrasebook_id=phrasebook_id))

    return render_template('new_phrasebook.html', templates=templates, languages=languages)

@app.route('/phrasebooks/<int:phrasebook_id>')
def view_phrasebook(phrasebook_id):
    db = get_db()
    phrasebook = db.execute('SELECT * FROM phrasebooks WHERE phrasebook_id = ?', (phrasebook_id,)).fetchone()
    sections = db.execute('SELECT * FROM phrasebook_sections WHERE phrasebook_id = ?', (phrasebook_id,)).fetchall()

    phrasebook_data = {'sections': []}
    for section in sections:
        phrases = db.execute('SELECT * FROM phrasebook_phrases WHERE section_id = ? ORDER BY position', (section['section_id'],)).fetchall()
        phrasebook_data['sections'].append({
            'name': section['name'],
            'phrases': [dict(phrase) for phrase in phrases]
        })

    return render_template('view_phrasebook.html', phrasebook=phrasebook, phrasebook_data=phrasebook_data)

@app.route('/phrasebooks/<int:phrasebook_id>/edit', methods=['GET', 'POST'])
def edit_phrasebook(phrasebook_id):
    db = get_db()
    phrasebook = db.execute('SELECT * FROM phrasebooks WHERE phrasebook_id = ?', (phrasebook_id,)).fetchone()

    if request.method == 'POST':
        translations = request.form.getlist('translations[]')
        romanizations = request.form.getlist('romanizations[]')

        sections = db.execute('SELECT * FROM phrasebook_sections WHERE phrasebook_id = ?', (phrasebook_id,)).fetchall()
        phrase_index = 0
        for section in sections:
            phrases = db.execute('SELECT * FROM phrasebook_phrases WHERE section_id = ? ORDER BY position', (section['section_id'],)).fetchall()
            for phrase in phrases:
                db.execute('UPDATE phrasebook_phrases SET translation = ?, romanized_translation = ? WHERE phrase_id = ?',
                           (translations[phrase_index], romanizations[phrase_index], phrase['phrase_id']))
                phrase_index += 1
        db.commit()
        return redirect(url_for('view_phrasebook', phrasebook_id=phrasebook_id))

    sections = db.execute('SELECT * FROM phrasebook_sections WHERE phrasebook_id = ?', (phrasebook_id,)).fetchall()
    phrasebook_data = {'sections': []}
    for section in sections:
        phrases = db.execute('SELECT * FROM phrasebook_phrases WHERE section_id = ? ORDER BY position', (section['section_id'],)).fetchall()
        phrasebook_data['sections'].append({
            'name': section['name'],
            'phrases': [dict(phrase) for phrase in phrases]
        })

    return render_template('edit_phrasebook.html', phrasebook=phrasebook, phrasebook_data=phrasebook_data)

@app.route('/templates/new', methods=['GET', 'POST'])
def new_template():
    if request.method == 'POST':
        template_name = request.form['template_name']
        db = get_db()
        cursor = db.execute('INSERT INTO templates (template_name) VALUES (?)', (template_name,))
        template_id = cursor.lastrowid

        sections = request.form.getlist('sections[]')
        for section_name in sections:
            cursor = db.execute('INSERT INTO template_sections (template_id, section_name) VALUES (?, ?)', (template_id, section_name))
            section_id = cursor.lastrowid
            phrases = request.form.getlist(f'phrases_{section_name}[]')
            for i, phrase in enumerate(phrases):
                db.execute('INSERT INTO template_phrases (section_id, position, phrase) VALUES (?, ?, ?)', (section_id, i, phrase))

        db.commit()
        return redirect(url_for('index'))
    return render_template('new_template.html')

@app.route('/')
def index():
    db = get_db()
    phrasebooks = db.execute('SELECT * FROM phrasebooks').fetchall()
    templates = db.execute('SELECT * FROM templates').fetchall()
    return render_template('index.html', phrasebooks=phrasebooks, templates=templates)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--service-account', required=True, help='Path to Google Cloud service account JSON file')
    parser.add_argument('--templates-dir', required=True, help='Path to Flask templates directory')
    parser.add_argument('--database', required=True, help='Path to the SQLite3 database file')
    args = parser.parse_args()

    app.config['SERVICE_ACCOUNT_FILE'] = args.service_account
    app.template_folder = args.templates_dir
    app.config['DATABASE'] = args.database

    # Create the database tables if they don't exist
    init_db()

    app.run(debug=True)
