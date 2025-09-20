import os
import shutil
from fastapi import HTTPException, status, UploadFile
from langchain_community.document_loaders import JSONLoader
from langchain_community.vectorstores import FAISS
from sentence_transformers import SentenceTransformer
from langchain_huggingface import HuggingFaceEmbeddings
from openai import AsyncOpenAI
import whisper
import json

from app.api.chatbot.schemas import ChatbotResponse
from app.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


class ChatbotService:
    transcript_filepath = "data/all_audios_transcripts.json"
    index_path = "data/chatbot_faiss_index"
    whisper_model = None
    embeddings = None

    @staticmethod
    def init_models():
        """Initialize embeddings and other heavy resources once at startup."""
        print("Initializing models and resources...")
        if ChatbotService.whisper_model is None:
            # Load Whisper model, you can choose different sizes like "tiny", "base", "small", "medium", "large"
            ChatbotService.whisper_model = whisper.load_model("tiny")
            print("Whisper model loaded.")
        if ChatbotService.embeddings is None:
            ChatbotService.embeddings = HuggingFaceEmbeddings(
                model_name="all-MiniLM-L6-v2"
            )
            print("Embeddings model loaded.")

    @staticmethod
    async def save_audio_file_locally(file: UploadFile) -> bool:
        try:
            final_path = None
            file_extension = os.path.splitext(file.filename)[1]
            file_name_without_ext = os.path.splitext(file.filename)[0]
            print(f"File extension: {file_extension}")
            if file_extension not in [".mp3", ".wav"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unsupported file type. Please upload an audio file.",
                )

            audio_upload_directory = "audio_upload"
            os.makedirs(audio_upload_directory, exist_ok=True)
            unique_filename = (
                f"{file_name_without_ext}_{str(os.urandom(4).hex())}{file_extension}"
            )
            final_path = os.path.join(audio_upload_directory, unique_filename)

            with open(final_path, "wb") as f:
                f.write(await file.read())

            print(f"Audio file saved successfully at: {final_path}")

            print("Starting transcription...")
            result = await ChatbotService.transcribe_audio(final_path)

            print("Transcription completed.")
            print(f"Saving transcriptions into json file")
            if os.path.exists(ChatbotService.transcript_filepath):
                with open(ChatbotService.transcript_filepath, "r") as json_file:
                    existing_data = json.load(json_file)
            else:
                existing_data = []

            existing_data.append(
                {"file_name": unique_filename, "transcription": result}
            )
            with open(ChatbotService.transcript_filepath, "w") as json_file:
                json.dump(existing_data, json_file, indent=4)

            print("Transcriptions saved successfully.")
            return True

        except HTTPException as http_exc:
            raise http_exc

        except Exception as e:
            print(f"Error in save_audio_file_locally: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error",
            )

        finally:
            if final_path and os.path.exists(final_path):
                os.remove(final_path)
                print(f"Temporary file {final_path} deleted.")

    @staticmethod
    async def transcribe_audio(file_path: str):
        try:
            if ChatbotService.whisper_model is None:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Whisper model is not initialized.",
                )

            result = ChatbotService.whisper_model.transcribe(
                audio=file_path, word_timestamps=True
            )

            cleaned_result = {
                "text": result["text"],
                "segments": [
                    {
                        "id": segment["id"],
                        "start": segment["start"],
                        "end": segment["end"],
                        "text": segment["text"],
                    }
                    for segment in result["segments"]
                ],
            }

            return cleaned_result

        except HTTPException as http_exc:
            raise http_exc
        except Exception as e:
            print(f"Error in transcribe_audio: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error",
            )

    @staticmethod
    async def get_answer_from_chatbot(question: str):
        """
        Retrieves an answer from the chatbot based on the given question.

        Args:
            question (str): The input question from the user.

        Returns:
            ChatbotResponse: A response object containing the question and answer.

        Raises:
            HTTPException: If no similar documents are found or if there is an error in constructing the RAG prompt, getting the answer from OpenAI, or if there is an internal server error.
        """
        try:
            similar_docs = await ChatbotService.query_faiss(
                user_query=question, index_path=ChatbotService.index_path
            )

            if not similar_docs:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No similar documents found",
                )

            print(f"Found {len(similar_docs)} similar documents.")
            rag_prompt = await ChatbotService.construct_rag_prompt(
                question=question, retrieved_docs=similar_docs
            )

            if not rag_prompt:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to construct RAG prompt",
                )

            answer = await ChatbotService.get_answer_from_openai(prompt=rag_prompt)

            if not answer:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to get answer from OpenAI",
                )

            print(f"\n\nAnswer: {answer}")

            return ChatbotResponse(question=question, answer=answer)

        except HTTPException as http_exc:
            raise http_exc

        except Exception as e:
            print(f"Error in get_answer_from_chatbot: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error",
            )

    @staticmethod
    async def create_index_for_chatbot():
        """
        Create a FAISS index from a JSON file and save it locally.

        This function is used to create a FAISS index from a JSON file containing
        product information. The index is then saved locally.

        Returns:
            bool: True if the index is created successfully, False otherwise.
        Raises:
            HTTPException: If the index creation fails.
        """
        try:
            created = await ChatbotService.create_faiss_index_from_json_and_store(
                file_path=ChatbotService.transcript_filepath,
                index_path=ChatbotService.index_path,
            )

            if not created:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create chatbot faiss index",
                )

        except HTTPException as http_exc:
            raise http_exc

        except Exception as e:
            print(f"Error in create_index_for_chatbot: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error",
            )

    @staticmethod
    async def create_faiss_index_from_json_and_store(file_path: str, index_path: str):
        """
        Create a FAISS index from a JSON file and save it locally.

        Args:
            file_path (str): Path to the JSON file.
            index_path (str): Path to save the FAISS index.
        """
        try:

            loader = JSONLoader(
                file_path=file_path, jq_schema=".[]", text_content=False
            )
            documents = loader.load()

            faiss_db = FAISS.from_documents(documents, ChatbotService.embeddings)

            faiss_db.save_local(index_path)

            return True

        except Exception as e:
            print(f"Error in create_faiss_index_from_json: {e}")
            return False

    @staticmethod
    async def query_faiss(user_query, index_path, top_k=5):
        """
        Given a user query, this function loads the persisted FAISS index,
        performs a similarity search, and returns the top_k matching documents.

        Args:
            user_query (str): The input query from the user.
            index_path (str): The path where the FAISS index is saved.
            top_k (int): Number of similar documents to return.

        Returns:
            list: A list of the top_k matching document objects.
        """
        try:
            if not os.path.exists(index_path):
                raise FileNotFoundError(
                    f"FAISS index not found at {index_path}. Please create the index first."
                )

            # Load the persisted FAISS index
            faiss_db = FAISS.load_local(
                index_path,
                ChatbotService.embeddings,
                allow_dangerous_deserialization=True,
            )

            # Perform similarity search
            results = faiss_db.similarity_search(user_query, k=top_k)

            return results

        except FileNotFoundError as fnf_error:
            print(f"Error in query_faiss: {fnf_error}")
            return []

        except Exception as e:
            print(f"Error in query_faiss: {e}")
            return []

    @staticmethod
    async def construct_rag_prompt(question, retrieved_docs):
        """
        Build a prompt that includes retrieved document content and the user's query.
        """
        try:
            # Simpler context without metadata
            # context = "\n\n".join([doc.page_content for doc in retrieved_docs])

            # Combine transcript contexts with file + segment metadata
            context_parts = []
            for doc in retrieved_docs:
                file_name = getattr(doc.metadata, "file_name", "Unknown File")
                segments = getattr(doc.metadata, "segments", None)

                if segments:
                    seg_text = "\n".join(
                        [
                            f"- [{s['start']}s → {s['end']}s] {s['text']}"
                            for s in segments
                        ]
                    )
                    context_parts.append(f"File: {file_name}\n{seg_text}")
                else:
                    context_parts.append(f"File: {file_name}\n{doc.page_content}")

            context = "\n\n".join(context_parts)

            # Build the final structured prompt
            prompt = (
                "You are an AI assistant specialized in answering questions from audio transcripts.\n\n"
                "Instructions:\n"
                "1. Use ONLY the information provided in the 'Context'.\n"
                "2. Always give a **natural, user-friendly answer first** (directly answering the question).\n"
                "3. After the natural answer, also include reference details:\n"
                "   - The audio file name\n"
                "   - The start and end time (in seconds)\n"
                "   - The exact transcript line\n"
                "4. If the answer is not in the context, reply exactly with:\n"
                "   'Unfortunately, we do not have an answer for that.'\n\n"
                f"Context (Audio Transcripts):\n{context}\n\n"
                f"User Question:\n{question}\n\n"
                "Your Answer (natural answer first, then references):"
            )

            return prompt

        except Exception as e:
            print(f"Error in construct_rag_prompt: {e}")
            return None

    @staticmethod
    async def get_answer_from_openai(prompt: str):
        """
        Send a prompt to the OpenAI chat completion model and retrieve the generated answer.

        Args:
            prompt (str): The prompt to send to the OpenAI chat completion model.

        Returns:
            str: The generated answer from the OpenAI chat completion model.

        Raises:
            Exception: If there is an error in sending the prompt or retrieving the answer.
        """
        try:

            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
            )

            answer = response.choices[0].message.content
            return answer

        except Exception as e:
            print(f"Error in get_answer_from_openai: {e}")
            return None

    @staticmethod
    async def delete_chatbot_data():

        try:
            DATA_DIR = "data"
            if os.path.exists(DATA_DIR):
                # remove entire data dir (safe and simple)
                shutil.rmtree(DATA_DIR)

            # recreate an empty folder so code won't break
            os.makedirs(DATA_DIR, exist_ok=True)
            print("Chatbot data deleted successfully.")
            return True

        except Exception as e:
            print(f"Error in delete_chatbot_data: {e}")
            return None
