from typing import List, Optional

from config.settings import settings
from database.fastapi_deps import _get_db
from fastapi import APIRouter, Depends, Header, HTTPException, status
from jose import JWTError, jwt
from schemas.language import (
    LanguageCreateV2,
    LanguageDetailResponse,
    LanguageListResponse,
    LanguageUpdateV2,
    Language_v2,
    LanguageBase,
)
from sqlalchemy.exc import IntegrityError
from utils.activity_logger import log_activity

from lib.orm.DB import DB
from lib.orm.tables import Languages

language_router = APIRouter(prefix="/api/v2/languages")


def _get_username_from_token(authorization: Optional[str] = Header(None)) -> Optional[str]:
    if not authorization:
        return None
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            return None
    except ValueError:
        return None

    candidate_keys = [
        settings.SECRET_KEY,
    ]

    for key in dict.fromkeys(candidate_keys):
        try:
            payload = jwt.decode(
                token,
                key,
                algorithms=[settings.ALGORITHM],
            )
            return payload.get("user_name")
        except JWTError:
            continue
    return None


@language_router.get(
    "",
    response_model=List[LanguageListResponse],
    summary="List all languages (v2)",
)
def list_languages(db: DB = Depends(_get_db)):
    try:
        languages = db.languages or []
        return [
            LanguageListResponse(
                lang_id=lang.code,
                lang_name=lang.name,
            )
            for lang in languages
            if lang.name.lower() != "auto"
        ]
    except Exception as e:
        db.logger.error(f"Failed to fetch languages: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal Server Error fetching languages"
        )  

@language_router.get(
    "/table",
    response_model=List[LanguageListResponse],
    summary="List all languages (v2)",
)
def list_languages(db: DB = Depends(_get_db)):
    try:
        languages = db.languages or []
        return [
            LanguageListResponse(
                lang_id=lang.code,
                lang_name=lang.name,
            )
            for lang in languages
        ]
    except Exception as e:
        db.logger.error(f"Failed to fetch languages: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal Server Error fetching languages"
        ) 

# @language_router.get(
#     "",
#     response_model=List[LanguageListResponse],
#     summary="List all languages (v2)",
# )
# def list_languages(db: DB = Depends(_get_db)):
#     return db.list_languages_with_metadata() or []

@language_router.get(
    "/{lang_id}",
    response_model=LanguageDetailResponse,
    summary="Get a language by ID (v2)",
)
def get_language(lang_id: int, db: DB = Depends(_get_db)):
    lang_name = db.get_language_name(lang_id)
    if lang_name is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Language with ID {lang_id} not found",
        )
    return LanguageDetailResponse(lang_id=lang_id, lang_name=lang_name)



# @language_router.get(
#     "/{lang_id}",
#     response_model=LanguageDetailResponse,
#     summary="Get a language by ID (v2)",
# )
# def get_language(lang_id: int, db: DB = Depends(_get_db)):
#     language = db.get_language_with_metadata(lang_id)
#     if language is None:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND, detail="Language not found"
#         )
#     return language


@language_router.post(
    "/create_DB.py",
    response_model=LanguageDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new language (based on DB.py)",
    
)
def create_language_v2(
    language: LanguageBase, 
    db: DB = Depends(_get_db), 
    authorization: Optional[str ]= Header(None)
):
    with db.Session() as session:
        existing_ids = [row[0] for row in session.query(Languages.lang_id).order_by(Languages.lang_id).all()]
        next_id = 1
        for id in existing_ids:
            if id != next_id:
                break
            next_id += 1
        
    lang_obj = db._DB__add_or_get_language_custom_Id(language.lang_name, next_id)
    if lang_obj is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Language '{language.lang_name}' already exists or ID conflict.",
        )
    
    username = _get_username_from_token(authorization)
    if username:
        log_activity(
            username=username,
            entity_type="Language",
            entity_id=lang_obj.lang_id,
            operation="created",
            note=f"Language '{lang_obj.lang_name}' created ",
            user_note=language.notes if hasattr(language, 'notes') else None,
        )
    
    return LanguageDetailResponse(
        lang_id=lang_obj.lang_id,
        lang_name=lang_obj.lang_name,
    )


# @language_router.post(
#     "/create_DB.py",
#     response_model=LanguageBase,
#     status_code=status.HTTP_201_CREATED,
#     summary="Create a new language (based on DB.py)",
# )
# def create_language_v3(language: LanguageBase, db: DB = Depends(_get_db)):
#     return db.__add_or_get_language(language)

# @language_router.post(
#     "/create_v2",
#     response_model=Language_v2,
#     status_code=status.HTTP_201_CREATED,
#     summary="Create a new language (v2)",
# )
# def create_language_v2(payload: Language_v2, db: DB = Depends(_get_db)):
#     return db.create_language_v2(payload)


@language_router.post(
    "/create",
    response_model=LanguageDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new language (v2)",
)
def create_language(
    payload: LanguageCreateV2,
    db: DB = Depends(_get_db),
    authorization: Optional[str] = Header(None),
):
    with db.Session() as session:
        try:
            # Get existing language IDs to find the next available ID
            existing_ids = [row[0] for row in session.query(Languages.lang_id).order_by(Languages.lang_id).all()]
            next_id = 1
            for id in existing_ids:
                if id != next_id:
                    break
                next_id += 1

            # Create the language with the payload's lang_name
            # lang_id = db.create_language_v2(payload.lang_name, next_id)

            lang_obj = db._DB__add_or_get_language_custom_Id(payload.lang_name, next_id)
            if lang_obj is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Language '{payload.lang_name}' already exists or ID conflict.",
                )

            
            # Get the created language
            # created = db.get_language_with_metadata(lang_id)
            # if created is None:
            #     raise HTTPException(
            #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            #         detail="Language created but could not be loaded.",
            #     )

            # Log the activity
            username = _get_username_from_token(authorization)
            if username:
                log_activity(
                    username=username,
                    entity_type="Language",
                    entity_id=lang_obj.lang_id,
                    operation="create",
                    note=f"Language '{lang_obj.lang_name}' created",
                    user_note=payload.notes,
                )

            # Return the created language in the expected format
            return LanguageDetailResponse(
                lang_id=lang_obj.lang_id,
                lang_name=lang_obj.lang_name
            )
            
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A language with the same name already exists.",
            )
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@language_router.put(
    "/update/{lang_id}",
    response_model=LanguageDetailResponse,
    summary="Update a language (v2)",
)
def update_language_v2(
    lang_id: int,
    payload: LanguageUpdateV2,
    db: DB = Depends(_get_db),
    authorization: Optional[str] = Header(None),
):
    update_data = payload.model_dump(exclude_unset=True)
    if not update_data:
        existing_name = db.get_language_name(lang_id)
        if existing_name is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Language not found"
            )
        return LanguageDetailResponse(
            lang_id=lang_id,
            lang_name=existing_name,
        )

    try:
        updated = db.update_language_v2(lang_id, update_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Language not found"
        )

    username = _get_username_from_token(authorization)
    if username:
        log_activity(
            username=username,
            entity_type="Language",
            entity_id=str(lang_id),
            operation="update",
            note="Language name updated",
            user_note=payload.notes,
        )

    return LanguageDetailResponse(
        lang_id=updated.lang_id,
        lang_name=updated.lang_name,
    )


@language_router.delete(
    "/delete/{lang_id}",
    summary="Delete a language (v2)",
)
def delete_language(
    lang_id: int,
    db: DB = Depends(_get_db),
    authorization: Optional[str] = Header(None),
):
    existing = db.get_language_name(lang_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Language not found"
        )

    try:
        if not db.delete_language_record(lang_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Language not found"
            )
    except ValueError as e:
        # Handle validation error for language in use
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )
    except IntegrityError as e:
        # Handle database integrity errors (fallback)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This language cannot be deleted because it is used in the Prompt or Response or LLM Prompt or Target table."
        )

    username = _get_username_from_token(authorization)
    if username:
        log_activity(
            username=username,
            entity_type="Language",
            entity_id=str(lang_id),
            operation="delete",
            note=f"Language '{existing}' deleted ",
            user_note=None,
        )

    return {"message": "Language deleted successfully"}
