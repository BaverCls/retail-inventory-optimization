"""Read queries over the canonical snapshot."""

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session

from app.models.retail import Product, SlotVisit, Visit, WeeklyProductSale
from app.schemas.retail import (
    AssortmentChange,
    CatalogProduct,
    MachineSlot,
    MachineSnapshot,
    OverviewSummary,
    ProductDetail,
    ProductMetadata,
    ProductPage,
    ProductPerformance,
    ProductPerformanceList,
    ProductWeeklySales,
    SalesTotals,
    StockObservation,
    WeeklySales,
)
from app.services.workbook import POS_ID

SALES_COLUMNS = (
    WeeklyProductSale.units_sold,
    WeeklyProductSale.revenue,
    WeeklyProductSale.gross_profit,
    WeeklyProductSale.units_spoiled,
    WeeklyProductSale.slot_observations,
    WeeklyProductSale.empty_on_arrival_count,
)


def sales_sums():
    return [func.coalesce(func.sum(column), 0).label(column.key) for column in SALES_COLUMNS]


def latest_visit(session: Session, product_id: int | None = None) -> Visit | None:
    statement = (
        select(Visit).order_by(Visit.visited_at.desc(), Visit.visit_id.desc()).limit(1)
    )
    if product_id is not None:
        statement = statement.where(
            select(SlotVisit.visit_id)
            .where(SlotVisit.visit_id == Visit.visit_id, SlotVisit.product_id == product_id)
            .exists()
        )
    return session.scalar(statement)


def overview(session: Session) -> OverviewSummary:
    first_at, last_at, visit_count = session.execute(
        select(func.min(Visit.visited_at), func.max(Visit.visited_at), func.count(Visit.visit_id))
    ).one()
    latest = latest_visit(session)
    historical_count = session.scalar(select(func.count(Product.product_id)))
    latest_count = 0
    if latest is not None:
        latest_count = session.scalar(
            select(func.count(func.distinct(SlotVisit.product_id))).where(
                SlotVisit.visit_id == latest.visit_id
            )
        )
    sales = SalesTotals(**session.execute(select(*sales_sums())).mappings().one())
    return OverviewSummary(
        pos_id=latest.pos_id if latest else POS_ID,
        first_visit_at=first_at,
        last_visit_at=last_at,
        visit_count=visit_count,
        historical_product_count=historical_count,
        latest_visit_product_count=latest_count,
        empty_on_arrival_rate=(
            sales.empty_on_arrival_count / sales.slot_observations if sales.slot_observations else None
        ),
        sales=sales,
    )


def weekly_sales(session: Session) -> list[WeeklySales]:
    week = WeeklyProductSale.week_start
    rows = session.execute(select(week, *sales_sums()).group_by(week).order_by(week)).mappings()
    return [WeeklySales(**row) for row in rows]


def largest_assortment_change(session: Session) -> AssortmentChange | None:
    """The visit whose product set differs most from the visit before it."""
    order = func.row_number().over(order_by=(Visit.visited_at, Visit.visit_id)).label("position")
    visits = select(Visit.visit_id, Visit.visited_at, order).subquery()
    present = (
        select(visits.c.position, SlotVisit.product_id)
        .join(SlotVisit, SlotVisit.visit_id == visits.c.visit_id)
        .distinct()
        .cte("present")
    )

    def unmatched(step: int):
        other = present.alias()
        # A change is counted at the later of the two visits.
        at = (present.c.position + (1 if step == 1 else 0)).label("position")
        return (
            select(at, func.count().label("products"))
            .outerjoin(other, (other.c.position == present.c.position + step)
                       & (other.c.product_id == present.c.product_id))
            .where(other.c.product_id.is_(None))
            .group_by(at)
            .subquery()
        )

    added, removed = unmatched(-1), unmatched(1)
    slots = (
        select(visits.c.position, func.count().label("slots"))
        .join(SlotVisit, SlotVisit.visit_id == visits.c.visit_id)
        .group_by(visits.c.position)
        .cte("slots")
    )
    before = slots.alias()
    total = func.coalesce(added.c.products, 0) + func.coalesce(removed.c.products, 0)
    row = session.execute(
        select(
            visits.c.visited_at,
            func.coalesce(added.c.products, 0).label("products_added"),
            func.coalesce(removed.c.products, 0).label("products_removed"),
            before.c.slots.label("slots_before"),
            slots.c.slots.label("slots_after"),
        )
        .join(slots, slots.c.position == visits.c.position)
        .join(before, before.c.position == visits.c.position - 1)
        .outerjoin(added, added.c.position == visits.c.position)
        .outerjoin(removed, removed.c.position == visits.c.position)
        .where(total > 0)
        .order_by(total.desc(), visits.c.position)
        .limit(1)
    ).mappings().one_or_none()
    return AssortmentChange(**row) if row else None


def machine_snapshot(session: Session) -> MachineSnapshot:
    latest = latest_visit(session)
    if latest is None:
        return MachineSnapshot(visit_id=None, visited_at=None, slots=[], largest_assortment_change=None)
    rows = session.execute(
        select(
            SlotVisit.slot_id, SlotVisit.tray_number, SlotVisit.column_number, SlotVisit.product_id,
            Product.name.label("product_name"), SlotVisit.capacity, SlotVisit.arrival_stock, SlotVisit.ending_stock,
        )
        .join(Product, Product.product_id == SlotVisit.product_id)
        .where(SlotVisit.visit_id == latest.visit_id)
        .order_by(SlotVisit.tray_number, SlotVisit.column_number, SlotVisit.slot_id)
    )
    return MachineSnapshot(
        visit_id=latest.visit_id,
        visited_at=latest.visited_at,
        slots=[MachineSlot.model_validate(row) for row in rows],
        largest_assortment_change=largest_assortment_change(session),
    )


def product_performance(session: Session) -> ProductPerformanceList:
    """Totals and weekly units for the whole catalog, aligned to one list of weeks."""
    latest = latest_visit(session)
    present = set(session.scalars(
        select(SlotVisit.product_id).where(SlotVisit.visit_id == latest.visit_id)
    )) if latest else set()
    totals = {
        row["product_id"]: row for row in session.execute(
            select(WeeklyProductSale.product_id, *sales_sums()).group_by(WeeklyProductSale.product_id)
        ).mappings()
    }
    # One row per product is several times faster to fetch than one row per product-week.
    recorded = cast(WeeklyProductSale.week_start, String) + ":" + cast(WeeklyProductSale.units_sold, String)
    units = {
        product_id: dict(pair.split(":") for pair in pairs.split(",")) for product_id, pairs in session.execute(
            select(WeeklyProductSale.product_id, func.aggregate_strings(recorded, ","))
            .group_by(WeeklyProductSale.product_id)
        )
    }
    weeks = sorted({week for sold in units.values() for week in sold})
    empty = {column.key: 0 for column in SALES_COLUMNS}
    products = session.scalars(select(Product).order_by(func.lower(Product.name), Product.product_id))
    return ProductPerformanceList(
        weeks=weeks,
        items=[
            ProductPerformance(
                **ProductMetadata.model_validate(product).model_dump(),
                present_at_latest_machine_visit=product.product_id in present,
                sales=SalesTotals(**totals.get(product.product_id, empty)),
                weekly_units=[units.get(product.product_id, {}).get(week) for week in weeks],
            )
            for product in products
        ],
    )


def list_products(
    session: Session, search: str, category: str, page: int, page_size: int
) -> ProductPage:
    filters = []
    if term := search.strip():
        filters.append(or_(
            Product.name.icontains(term, autoescape=True),
            cast(Product.product_id, String) == term,
        ))
    if term := category.strip():
        filters.append(func.lower(Product.category) == term.lower())
    total = session.scalar(select(func.count(Product.product_id)).where(*filters))
    final_visit_id = (
        select(Visit.visit_id).order_by(Visit.visited_at.desc(), Visit.visit_id.desc()).limit(1).scalar_subquery()
    )
    present_at_final_visit = (
        select(SlotVisit.product_id)
        .where(SlotVisit.visit_id == final_visit_id, SlotVisit.product_id == Product.product_id)
        .exists()
    )
    products = session.execute(
        select(Product, present_at_final_visit)
        .where(*filters)
        .order_by(func.lower(Product.name), Product.product_id)
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return ProductPage(
        items=[
            CatalogProduct(
                **ProductMetadata.model_validate(product).model_dump(),
                present_at_latest_machine_visit=present,
            )
            for product, present in products
        ],
        page=page,
        page_size=page_size,
        total=total,
    )


def product_detail(session: Session, product_id: int) -> ProductDetail | None:
    product = session.get(Product, product_id)
    if product is None:
        return None

    sales_row = session.execute(
        select(*sales_sums()).where(WeeklyProductSale.product_id == product_id)
    ).mappings().one()
    last_seen = latest_visit(session, product_id)
    latest = latest_visit(session) if last_seen else None
    stock = None
    if last_seen is not None:
        totals = session.execute(
            select(
                func.count().label("slot_count"),
                func.sum(SlotVisit.capacity).label("capacity"),
                func.sum(SlotVisit.arrival_stock).label("arrival_stock"),
                func.sum(SlotVisit.ending_stock).label("ending_stock"),
            ).where(SlotVisit.visit_id == last_seen.visit_id, SlotVisit.product_id == product_id)
        ).mappings().one()
        stock = StockObservation(
            visit_id=last_seen.visit_id, visited_at=last_seen.visited_at, **totals
        )

    return ProductDetail(
        **ProductMetadata.model_validate(product).model_dump(),
        sales=SalesTotals(**sales_row),
        latest_stock_observation=stock,
        present_at_latest_machine_visit=(
            latest is not None and last_seen is not None and latest.visit_id == last_seen.visit_id
        ),
    )


def product_weekly_sales(session: Session, product_id: int) -> list[ProductWeeklySales] | None:
    if session.get(Product, product_id) is None:
        return None
    rows = session.execute(
        select(
            WeeklyProductSale.week_start,
            *SALES_COLUMNS,
            WeeklyProductSale.distinct_slots,
            WeeklyProductSale.average_slot_capacity,
            WeeklyProductSale.average_unit_price,
        ).where(WeeklyProductSale.product_id == product_id).order_by(WeeklyProductSale.week_start)
    ).mappings()
    return [ProductWeeklySales(**row) for row in rows]
