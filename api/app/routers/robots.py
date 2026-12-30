
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.robot import Robot
from app.schemas.robot import RobotCreate, RobotRead, RobotUpdate


router = APIRouter(
    prefix="/robots",
    tags=["Robots"]
)


@router.post(
    "/",
    response_model=RobotRead,
    status_code=status.HTTP_201_CREATED
)
def create_robot(
    robot_data: RobotCreate,
    db: Session = Depends(get_db)
):
    robot = Robot(**robot_data.model_dump())

    db.add(robot)
    db.commit()
    db.refresh(robot)

    return robot


@router.get("/", response_model=list[RobotRead])
def get_robots(db: Session = Depends(get_db)):
    return db.query(Robot).all()


@router.get("/{robot_id}", response_model=RobotRead)
def get_robot(
    robot_id: int,
    db: Session = Depends(get_db)
):
    robot = db.query(Robot).filter(
        Robot.id_robot == robot_id
    ).first()

    if robot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )

    return robot


@router.put("/{robot_id}", response_model=RobotRead)
def update_robot(
    robot_id: int,
    robot_data: RobotUpdate,
    db: Session = Depends(get_db)
):
    robot = db.query(Robot).filter(
        Robot.id_robot == robot_id
    ).first()

    if robot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )

    update_data = robot_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(robot, field, value)

    db.commit()
    db.refresh(robot)

    return robot


@router.delete(
    "/{robot_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_robot(
    robot_id: int,
    db: Session = Depends(get_db)
):
    robot = db.query(Robot).filter(
        Robot.id_robot == robot_id
    ).first()

    if robot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Robot not found"
        )

    db.delete(robot)
    db.commit()
