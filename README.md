# Installation

## Clone the Repository

```bash
git clone https://github.com/adrs/phrasebook.git
```

## Enable Google Cloud APIs

These steps assume you already have a Google Cloud account with a project.

Click the enable button on each for each API:

- `https://console.cloud.google.com/apis/library/translate.googleapis.com?project=[project id]`
- `https://console.cloud.google.com/apis/library/texttospeech.googleapis.com/metrics?project=[project id]`

<!-- TODO: convert this into a setup script -->
## Create a Google Cloud Service Account

Install the [gcloud CLI](https://cloud.google.com/sdk/docs/install)

```bash
gcloud auth login

export CLOUDSDK_CORE_PROJECT="[google cloud project id]"

# Create the Service Account
gcloud iam service-accounts create phrase-book \
    --display-name="Phrase Book"

# Grant Cloud Translation API User role
gcloud projects add-iam-policy-binding $CLOUDSDK_CORE_PROJECT \
    --member="serviceAccount:phrase-book@$CLOUDSDK_CORE_PROJECT.iam.gserviceaccount.com" \
    --role="roles/cloudtranslate.user"

# Create and Download the Service Account Key
gcloud iam service-accounts keys create phrase-book-key.json \
    --iam-account="phrase-book@$CLOUDSDK_CORE_PROJECT.iam.gserviceaccount.com"
```


## Install Dependencies

```bash
python3 -m venv ~/.virtualenvs/phrasebook
source ~/.virtualenvs/phrasebook/bin/activate
pip install -r requirements.txt
```

## Start the App

```bash
python app.py --service-account phrase-book-key.json --templates-dir templates --database phrasebook.db
```
