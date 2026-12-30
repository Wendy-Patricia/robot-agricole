from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, create_model


def get_column_type(column):
    """
    Récupère le type Python correspondant au type de la colonne SQLAlchemy.
    """
    try:
        python_type = column.type.python_type
    except (NotImplementedError, AttributeError):
        python_type = Any

    if column.nullable:
        return Optional[python_type]

    return python_type


def build_schemas(model):
    """
    Génère automatiquement les schémas Create, Update et Read
    à partir d'un modèle SQLAlchemy.
    """

    create_fields = {}
    update_fields = {}
    read_fields = {}

    for column in model.__table__.columns:

        column_name = column.name
        column_type = get_column_type(column)

        # Schéma Read : contient toutes les colonnes.
        read_fields[column_name] = (
            column_type,
            ...
        )

        # La clé primaire n'est pas demandée lors de la création ou modification.
        if column.primary_key:
            continue

        # Schéma Create
        has_default = (
            column.default is not None
            or column.server_default is not None
            or column.autoincrement is True
        )

        if column.nullable or has_default:
            create_fields[column_name] = (
                Optional[column_type],
                None
            )
        else:
            create_fields[column_name] = (
                column_type,
                ...
            )

        # Schéma Update : tous les champs sont facultatifs.
        update_fields[column_name] = (
            Optional[column_type],
            None
        )

    schema_config = ConfigDict(from_attributes=True)

    CreateSchema = create_model(
        f"{model.__name__}Create",
        __config__=schema_config,
        **create_fields
    )

    UpdateSchema = create_model(
        f"{model.__name__}Update",
        __config__=schema_config,
        **update_fields
    )

    ReadSchema = create_model(
        f"{model.__name__}Read",
        __config__=schema_config,
        **read_fields
    )

    return CreateSchema, UpdateSchema, ReadSchema