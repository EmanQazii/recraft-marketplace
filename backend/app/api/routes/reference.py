"""Public reference endpoints: material types for the listing form, template categories for
the project filters and the craftsman skill list, and the unit service (task 1.3) so the app
can prefill sizes from text such as "8x4 ft, 18mm"."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.listings import MaterialCategoryOut
from app.schemas.templates import TemplateCategoryOut
from app.schemas.units import ConvertIn, ConvertOut, SizeParseIn, SizeParseOut
from app.services import listings, templates, units

router = APIRouter(tags=["reference"])


@router.get("/material-types", response_model=list[MaterialCategoryOut])
def material_types(db: Session = Depends(get_db)):
    """Categories with their material types, in display order."""
    return listings.material_catalogue(db)


@router.get("/template-categories", response_model=list[TemplateCategoryOut])
def template_categories(db: Session = Depends(get_db)):
    """Project categories in display order. The same ids are the craftsman skill_category_ids (C10)."""
    return templates.categories(db)


@router.post("/units/parse", response_model=SizeParseOut)
def parse_size(body: SizeParseIn):
    """Free text to mm: "8x4 ft, 18mm" gives 2438 x 1219 x 18. Length is the longer side."""
    s = units.parse_size(body.text, body.default_unit)
    return SizeParseOut(length_mm=s.length_mm, width_mm=s.width_mm, thickness_mm=s.thickness_mm)


@router.post("/units/convert", response_model=ConvertOut)
def convert(body: ConvertIn):
    """One value to integer mm: "3/4" in inches gives 19."""
    return ConvertOut(mm=units.to_mm(body.value, body.unit))
