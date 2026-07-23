from fastapi import APIRouter, HTTPException, status
from backend.database.repositories import courses as course_repo
from backend.models.courses import CourseCreate, CourseOut, CourseUpdate
from backend.utils.course_cleanup import cleanup_course_local_data
router = APIRouter(prefix="/api/courses", tags=["courses"])

@router.get("", response_model=list[CourseOut])
def list_courses() -> list[CourseOut]:
    return [CourseOut(**item) for item in course_repo.list_courses()]


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate) -> CourseOut:
    name = payload.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ders adı boş olamaz.",
        )
    created = course_repo.create_course(name)
    return CourseOut(**created)


@router.get("/{course_id}", response_model=CourseOut)
def get_course(course_id: int) -> CourseOut:
    course = course_repo.get_course(course_id)
    if course is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )
    return CourseOut(**course)


@router.put("/{course_id}", response_model=CourseOut)
def update_course(course_id: int, payload: CourseUpdate) -> CourseOut:
    name = payload.name.strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ders adı boş olamaz.",
        )
    updated = course_repo.update_course(course_id, name)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )
    return CourseOut(**updated)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int) -> None:
    deleted = course_repo.delete_course(course_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ders bulunamadı.",
        )
    cleanup_course_local_data(course_id)
