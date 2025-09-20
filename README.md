# 🎤 FastAPI RAG Chatbot with Audio Upload & FAISS

A **Retrieval-Augmented Generation (RAG) chatbot** built with **FastAPI**, **Whisper**, **FAISS**, **LangChain**, **HuggingFace embeddings**, and **OpenAI GPT-4o-mini**.  
This project allows you to upload audio files, automatically transcribe them, create a FAISS index, and chat with the AI using the audio transcripts.

---

## 🚀 Features

- **FastAPI Backend** – lightweight and production-ready.
- **Audio Upload & Transcription** – supports `.mp3` and `.wav` files using **Whisper**.
- **JSON Transcript Storage** – transcripts are saved in `data/all_audios_transcripts.json`.
- **FAISS Vector Store** – efficient similarity search for retrieval.
- **HuggingFace Embeddings** – `all-MiniLM-L6-v2` for efficient embeddings.
- **RAG Prompting** – GPT-4o-mini generates context-aware responses.
- **REST API Endpoints** – upload audio, create index, chat with bot.

---

## I - 📦 Installation

1. **Clone the repo**

2. **Create & activate virtual environment**

```bash
python -m venv venv
source venv/bin/activate   # Linux / macOS
venv\Scripts\activate      # Windows
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

> ⚠️ **Note:** Whisper requires **ffmpeg** to be installed on your system.  
> Most Linux/Mac machines can install it via package manager:
>
> ```bash
> # on Ubuntu or Debian
> sudo apt update && sudo apt install ffmpeg
>
> # on Arch Linux
> sudo pacman -S ffmpeg
>
> # on MacOS using Homebrew (https://brew.sh/)
> brew install ffmpeg
>
> # on Windows using Chocolatey (https://chocolatey.org/)
> choco install ffmpeg
>
> # on Windows using Scoop (https://scoop.sh/)
> scoop install ffmpeg
> ```
>
> Please if you face any error while setup whisper or ffmpeg, please visit [https://github.com/openai/whisper]

4. **Setup environment variables**  
   Create a `.env` file in the project root:

```env
APP_NAME= FastAPI RAG Chatbot with Audio
HOST=127.0.0.1
PORT=8000
API_PREFIX=/api/v1
RELOAD=True
OPENAI_API_KEY=your_openai_api_key_here
```

---

## II - ▶️ Run the Server

Start the FastAPI server:

```bash
python server.py
```

The server will start at:

```
http://127.0.0.1:8000
```

Access the **Swagger docs**:

```
http://127.0.0.1:8000/api/v1/docs/#/
```

---

## III - 📂 API Endpoints

### 1️⃣ Upload Audio

Upload an audio file to transcribe and store the transcript.

**Endpoint:**

```http
POST /api/v1/upload-audio
```

**Request:**

- Form-data `file`: `.mp3` or `.wav` audio file

**Response:**

```json
{
  "message": "Success",
  "success": true,
  "payload": null,
  "meta": null
}
```

> 🔹 The uploaded audio will be transcribed and stored in `data/all_audios_transcripts.json`.

---

### 2️⃣ Create Index

Build a FAISS index from all transcribed audio files.

**Endpoint:**

```http
POST /api/v1/create-index
```

**Response:**

```json
{
  "message": "Success",
  "success": true,
  "payload": null,
  "meta": null
}
```

> ⚠️ Must be called **after uploading audio** to ensure the chatbot can find documents.

---

### 3️⃣ Chat with Bot

Ask a question and get answers based on audio transcripts.

**Endpoint:**

```http
POST /api/v1/chat
```

**Request Body:**

```json
{
  "question": "Who is the English teacher?"
}
```

**Response:**

```json
{
  "message": "Success",
  "success": true,
  "payload": {
    "question": "Who is the English teacher?",
    "answer": "The English teacher is Tarsana, who introduces herself at the beginning of the audio. \n\nReference details:\n- Audio file name: Fenir_332a6630.wav\n- Start and end time: 0 to 2.4 seconds\n- Exact transcript line: \"Hello there, I'm Tarsana, your English teacher.\""
  },
  "meta": null
}
```

---

## IV - ⚡ Example Flow

1. Run **POST `/api/v1/upload-audio`** → upload your audio file(s).
2. Run **POST `/api/v1/create-index`** → create FAISS index from all transcripts.
3. Run **POST `/api/v1/chat`** with your question → chatbot retrieves relevant context and answers using GPT-4o-mini.

---

## V - External Tips

This project also supports working with **multiple audio files** for chat using OpenAI Whisper.  
For example, if you have 100 audio files, you can upload them one by one.  
After creating the index, the AI will have knowledge of all those 100 audios and you can chat with it as if they were a single combined source.

⚠️ **Recommendation**:  
For best performance, it is recommended to use a maximum of **10 audio files**, with each file being at least **1 minute long**.  
You can still upload more files, but keep in mind that transcription and knowledge base creation will take significantly longer as the number of files increases.

### Workflow

1. **Upload Audio Files**  
   Upload all audio files one by one via API:  
   `POST /api/v1/upload-audio`

2. **Create Index**  
   After uploading all audio files, create the index:  
   `POST /api/v1/create-index`

3. **Chat**  
   Once the index is ready, you can start asking questions:  
   `POST /api/v1/chat`

### Resetting Data

If you want to start over with a new set of audio files, reset the project data:  
`DELETE /api/v1/chatbot/reset-data`
