from fastapi import APIRouter, Body, status, File, UploadFile

from app.http_response_model import CommonResponse
from app.api.chatbot.schemas import ChatbotRequest, ChatbotResponse
from app.api.chatbot.service import ChatbotService

router = APIRouter()


@router.post(
    "/upload-audio",
    name="upload audio file and transcribe it",
    status_code=status.HTTP_200_OK,
    response_model=CommonResponse[bool],
)
async def chatbot_upload_audio(file: UploadFile = File(...)):
    await ChatbotService.save_audio_file_locally(file=file)

    return CommonResponse(
        message="Success",
        success=True,
        payload=None,
        meta=None,
    )


@router.post(
    "/create-index",
    name="create index for chatbot from audio transcripts",
    status_code=status.HTTP_200_OK,
    response_model=CommonResponse[bool],
)
async def chatbot_create_index():
    await ChatbotService.create_index_for_chatbot()

    return CommonResponse(
        message="Success",
        success=True,
        payload=None,
        meta=None,
    )


@router.post(
    "/chat",
    name="chat with the chatbot and get answer",
    status_code=status.HTTP_200_OK,
    response_model=CommonResponse[ChatbotResponse],
)
async def chatbot_get_answer(
    request: ChatbotRequest = Body(...),
):

    result = await ChatbotService.get_answer_from_chatbot(question=request.question)

    return CommonResponse(
        message="Success",
        success=True,
        payload=result,
        meta=None,
    )


@router.delete(
    "/reset-data",
    name="Chatbot: Reset Data, if you want to start over with new set of audio files.",
    status_code=status.HTTP_200_OK,
    response_model=CommonResponse[bool],
)
async def reset_chatbot_data():
    await ChatbotService.delete_chatbot_data()

    return CommonResponse(
        message="Success",
        success=True,
        payload=None,
        meta=None,
    )
