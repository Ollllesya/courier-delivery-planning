from app.db.models import Parcel

TYPE_LABELS = {"walk": "Пішки", "bike": "Велосипед", "car": "Авто"}
STATUS_LABELS = {
    "new": "Нова",
    "assigned": "Призначена",
    "delivered": "Доставлено",
    "failed": "Не вдалося доставити",
}
FAILURE_LABELS = {
    "recipientAbsent": "Отримувача немає на місці",
    "refused": "Отримувач відмовився",
    "addressNotFound": "Адресу не знайдено",
    "other": "Інша причина",
}
PRIORITY_LABELS = {"medium": "Середній", "high": "Високий"}
REASON_LABELS = {
    "addressNotRecognized": "Адресу не розпізнано",
    "unreachable": "Адреса поза досяжністю для всіх типів кур'єрів",
    "notEnoughCouriers": "Недостатньо доступних кур'єрів",
}


def describe_status(parcel: Parcel) -> str:
    label = STATUS_LABELS[parcel.status]
    if parcel.status != "failed" or not parcel.failure_reason:
        return label
    reason = FAILURE_LABELS.get(parcel.failure_reason, parcel.failure_reason)
    note = f"{reason}: {parcel.failure_comment}" if parcel.failure_comment else reason
    return f"{label} — {note}"


def describe_unassigned(reason: str, parcel: Parcel) -> str:
    if reason == "tooBigForAnyType":
        dims = f"{parcel.length_cm:g}×{parcel.width_cm:g}×{parcel.height_cm:g}"
        return f"Габарити {dims} см не підходять жодному типу кур'єра"
    return REASON_LABELS.get(reason, reason)
