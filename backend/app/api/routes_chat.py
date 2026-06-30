from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.repositories.log_repository import LogRepository
from app.schemas.chat_schema import ChatAskRequest, ChatAskResponse, ChatSourceResponse
from app.security.dependencies import get_current_user
from app.services.answer_service import AnswerService
from app.services.chat_retrieval_service import ChatRetrievalService
from app.services.llm_service import LLMService
from app.services.prompt_builder import LegalPromptBuilder
from app.services.search_service import SearchValidationError


router = APIRouter(prefix="/chat", tags=["chat"])

chat_retrieval_service = ChatRetrievalService()
answer_service = AnswerService()
llm_service = LLMService()
prompt_builder = LegalPromptBuilder()
log_repository = LogRepository()


@router.post("/ask", response_model=ChatAskResponse)
def ask_question(
    request: ChatAskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatAskResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question must not be empty.",
        )

    try:
        retrieval_results = chat_retrieval_service.search(
            db,
            query=question,
            limit=request.limit,
        )
    except SearchValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    source_dicts = answer_service.build_sources(retrieval_results)

    if get_settings().use_llm_answer:
        try:
            prompt_bundle = prompt_builder.build(
                question=question,
                sources=source_dicts,
            )
            answer = llm_service.generate_answer(
                question=question,
                sources=source_dicts,
                system_prompt=prompt_bundle.system_prompt,
                user_prompt=prompt_bundle.user_prompt,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"LLM answer generation failed: {exc}",
            ) from exc
    else:
        answer = answer_service.build_draft_answer(retrieval_results)

    question_log = log_repository.create_question_log(
        db,
        question=question,
        answer=answer,
        used_sources=source_dicts,
        user_id=current_user.id,
    )

    return ChatAskResponse(
        question_log_id=question_log.id,
        question=question,
        answer=answer,
        sources=[ChatSourceResponse(**source) for source in source_dicts],
        retrieval_results_count=len(retrieval_results),
    )