from .session_generation import (
    SessionConflictError,
    activate_program,
    extend_program,
    preview_program_extension,
    preview_program_sessions,
)

from .session_management import (
    cancel_session,
    complete_session,
    preview_session_reschedule,
    reschedule_session,
)

from .session_instructors import (
    add_session_instructor,
    remove_session_instructor,
    replace_session_instructor,
    update_session_instructor,
)

from .disruptions import (
    create_disruption,
    create_makeup_session,
    find_affected_sessions,
    preview_makeup_session,
    resolve_disruption,
    waive_makeup,
)
from .program_updates import update_active_program

from .smart_scheduling import (
    suggest_program_schedules,
    suggest_session_slots,
)
