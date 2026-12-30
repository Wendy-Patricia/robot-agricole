from fastapi import (
    APIRouter,
    Body,
    Depends,
    HTTPException,
    status
)

from pydantic import BaseModel, ValidationError

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.dependencies import get_db


def create_crud_router(
    model,
    create_schema: type[BaseModel],
    update_schema: type[BaseModel],
    read_schema: type[BaseModel],
    prefix: str,
    tags: list[str]
):
    """
    Crée automatiquement les cinq opérations CRUD
    pour un modèle SQLAlchemy.
    """

    router = APIRouter(
        prefix=prefix,
        tags=tags
    )

    # CREATE : créer une nouvelle ressource.
    @router.post(
        "/",
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED
    )
    def create_resource(
        payload: dict = Body(...),
        db: Session = Depends(get_db)
    ):
        try:
            validated_data = create_schema.model_validate(payload)

            resource = model(
                **validated_data.model_dump(exclude_unset=True)
            )

            db.add(resource)
            db.commit()
            db.refresh(resource)

            return resource

        except ValidationError as error:
            db.rollback()
            raise HTTPException(
                status_code=422,
                detail=error.errors()
            )

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Impossible de créer cette ressource : contrainte de base de données violée."
            )

    # READ ALL : récupérer toutes les ressources.
    @router.get(
        "/",
        response_model=list[read_schema]
    )
    def get_resources(
        skip: int = 0,
        limit: int = 100,
        db: Session = Depends(get_db)
    ):
        return (
            db.query(model)
            .offset(skip)
            .limit(limit)
            .all()
        )

    # READ ONE : récupérer une ressource par son identifiant.
    @router.get(
        "/{item_id}",
        response_model=read_schema
    )
    def get_resource(
        item_id: int,
        db: Session = Depends(get_db)
    ):
        resource = db.get(model, item_id)

        if resource is None:
            raise HTTPException(
                status_code=404,
                detail="Ressource introuvable."
            )

        return resource

    # UPDATE : modifier une ressource existante.
    @router.put(
        "/{item_id}",
        response_model=read_schema
    )
    def update_resource(
        item_id: int,
        payload: dict = Body(...),
        db: Session = Depends(get_db)
    ):
        resource = db.get(model, item_id)

        if resource is None:
            raise HTTPException(
                status_code=404,
                detail="Ressource introuvable."
            )

        try:
            validated_data = update_schema.model_validate(payload)

            update_data = validated_data.model_dump(
                exclude_unset=True
            )

            if not update_data:
                raise HTTPException(
                    status_code=400,
                    detail="Aucun champ à modifier."
                )

            for field, value in update_data.items():
                setattr(resource, field, value)

            db.commit()
            db.refresh(resource)

            return resource

        except ValidationError as error:
            db.rollback()
            raise HTTPException(
                status_code=422,
                detail=error.errors()
            )

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Impossible de modifier cette ressource : contrainte de base de données violée."
            )

    # DELETE : supprimer une ressource.
    @router.delete(
        "/{item_id}",
        status_code=status.HTTP_204_NO_CONTENT
    )
    def delete_resource(
        item_id: int,
        db: Session = Depends(get_db)
    ):
        resource = db.get(model, item_id)

        if resource is None:
            raise HTTPException(
                status_code=404,
                detail="Ressource introuvable."
            )

        try:
            db.delete(resource)
            db.commit()

        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Impossible de supprimer cette ressource : elle est utilisée par d'autres enregistrements."
            )

    return router