from enum import StrEnum


class TaskStatus(StrEnum):
    OFFEN = "offen"
    GEPLANT = "geplant"
    ZUGEWIESEN = "zugewiesen"
    IN_BEARBEITUNG = "in_bearbeitung"
    WARTET_AUF_RUECKMELDUNG = "wartet_auf_rueckmeldung"
    QUALITAETSKONTROLLE = "qualitaetskontrolle"
    UEBERARBEITUNG = "ueberarbeitung"
    WARTET_AUF_FREIGABE = "wartet_auf_freigabe"
    ABGESCHLOSSEN = "abgeschlossen"
    FEHLGESCHLAGEN = "fehlgeschlagen"


class WorkStatus(StrEnum):
    IDLE = "idle"
    WORKING = "working"
    MEETING = "meeting"
    WAITING = "waiting"
    BREAK = "break"
    ERROR = "error"
    STOPPED = "stopped"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProviderType(StrEnum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    XAI = "xai"
    OLLAMA = "ollama"
    LM_STUDIO = "lm_studio"
    OPENAI_COMPATIBLE = "openai_compatible"


class ActorType(StrEnum):
    USER = "user"
    EMPLOYEE = "employee"
    SYSTEM = "system"


class TaskPriority(StrEnum):
    LOW = "niedrig"
    MEDIUM = "mittel"
    HIGH = "hoch"
    URGENT = "dringend"


ALLOWED_TASK_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.OFFEN: {
        TaskStatus.GEPLANT,
        TaskStatus.ZUGEWIESEN,
        TaskStatus.FEHLGESCHLAGEN,
    },
    TaskStatus.GEPLANT: {
        TaskStatus.ZUGEWIESEN,
        TaskStatus.OFFEN,
        TaskStatus.FEHLGESCHLAGEN,
    },
    TaskStatus.ZUGEWIESEN: {
        TaskStatus.IN_BEARBEITUNG,
        TaskStatus.OFFEN,
        TaskStatus.FEHLGESCHLAGEN,
    },
    TaskStatus.IN_BEARBEITUNG: {
        TaskStatus.WARTET_AUF_RUECKMELDUNG,
        TaskStatus.QUALITAETSKONTROLLE,
        TaskStatus.WARTET_AUF_FREIGABE,
        TaskStatus.UEBERARBEITUNG,
        TaskStatus.FEHLGESCHLAGEN,
        TaskStatus.ABGESCHLOSSEN,
    },
    TaskStatus.WARTET_AUF_RUECKMELDUNG: {
        TaskStatus.IN_BEARBEITUNG,
        TaskStatus.FEHLGESCHLAGEN,
    },
    TaskStatus.QUALITAETSKONTROLLE: {
        TaskStatus.UEBERARBEITUNG,
        TaskStatus.WARTET_AUF_FREIGABE,
        TaskStatus.ABGESCHLOSSEN,
        TaskStatus.FEHLGESCHLAGEN,
    },
    TaskStatus.UEBERARBEITUNG: {
        TaskStatus.IN_BEARBEITUNG,
        TaskStatus.QUALITAETSKONTROLLE,
        TaskStatus.FEHLGESCHLAGEN,
    },
    TaskStatus.WARTET_AUF_FREIGABE: {
        TaskStatus.ABGESCHLOSSEN,
        TaskStatus.UEBERARBEITUNG,
        TaskStatus.FEHLGESCHLAGEN,
    },
    TaskStatus.ABGESCHLOSSEN: set(),
    TaskStatus.FEHLGESCHLAGEN: {TaskStatus.OFFEN, TaskStatus.UEBERARBEITUNG},
}