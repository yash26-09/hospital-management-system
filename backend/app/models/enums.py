import enum


class UserRole(enum.StrEnum):
    doctor = "doctor"
    staff = "staff"
    admin = "admin"


class Sex(enum.StrEnum):
    male = "male"
    female = "female"
    other = "other"


class FormInstanceStatus(enum.StrEnum):
    draft = "draft"
    submitted = "submitted"
    amended = "amended"


class MediaKind(enum.StrEnum):
    image = "image"
    video = "video"
    document = "document"
    audio = "audio"


class MediaStatus(enum.StrEnum):
    pending = "pending"  # presigned URL issued, browser has not confirmed yet
    uploaded = "uploaded"  # browser confirmed; thumbnail may still be generating
    ready = "ready"  # thumbnail present (or not applicable)
    failed = "failed"


class AuditAction(enum.StrEnum):
    login = "login"
    login_failed = "login_failed"
    create = "create"
    update = "update"
    soft_delete = "soft_delete"
    restore = "restore"
    view = "view"
    download = "download"
    upload_init = "upload_init"
    upload_complete = "upload_complete"
    export_pdf = "export_pdf"
