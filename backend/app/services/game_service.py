"""Game repository queries, immutable version storage, and server-authoritative gameplay."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.ai.evaluation.duplication import compute_content_hash
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models import (
    Bookmark,
    EvidenceSource,
    Game,
    GameSession,
    GameVersion,
    PlayerEvent,
    Question,
    Topic,
    User,
    UserPreference,
)
from app.schemas.games import strip_answers_for_player
from app.utils.text import normalize_answer, slugify


def _count_items(content: dict[str, Any]) -> int:
    gtype = content.get("game_type")
    if gtype == "multiple_choice":
        return len(content.get("questions", []))
    if gtype == "true_false":
        return len(content.get("statements", []))
    if gtype == "word_scramble":
        return len(content.get("puzzles", []))
    if gtype == "matching":
        return len(content.get("pairs", []))
    return 0


def create_game_with_version(
    db: Session,
    content: dict[str, Any],
    *,
    topic_id: str | None = None,
    strategy_id: str | None = None,
    generation_reason: str = "",
    evidence_ids: list[str] | None = None,
    provider: str = "fixture",
    model_id: str = "deterministic-fixture-v1",
    prompt_version: str = "v1.0",
    is_fixture: bool = True,
    status: str = "draft",
    quality_score: float | None = None,
) -> tuple[Game, GameVersion]:
    title = str(content.get("title") or "Untitled Game")[:200]
    base_slug = slugify(title, max_length=140)
    slug = base_slug
    if db.scalar(select(Game.id).where(Game.slug == slug)):
        slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"

    now = datetime.now(UTC)
    game = Game(
        slug=slug,
        title=title,
        description=str(content.get("description") or ""),
        game_type=str(content.get("game_type") or "multiple_choice"),
        category=str(content.get("category") or "general").lower(),
        difficulty=str(content.get("difficulty") or "medium").lower(),
        estimated_duration_seconds=int(content.get("estimated_duration_seconds") or 45),
        status=status,
        topic_id=topic_id,
        strategy_id=strategy_id,
        generation_reason=generation_reason,
        quality_score=quality_score,
        is_fixture=is_fixture,
        published_at=now if status == "published" else None,
    )
    db.add(game)
    db.flush()

    gv = GameVersion(
        game_id=game.id,
        version_number=1,
        schema_version=str(content.get("schema_version") or "1.0"),
        content=content,
        content_hash=compute_content_hash(content),
        evidence_ids=list(evidence_ids or []),
        provider=provider,
        model_id=model_id,
        prompt_version=prompt_version,
        strategy_id=strategy_id,
        is_fixture=is_fixture,
        status=status,
        quality_score=quality_score,
    )
    db.add(gv)
    db.flush()

    # Persist normalized question/item rows for analytics and strict server-side validation
    gtype = gv.content.get("game_type")
    if gtype == "multiple_choice":
        for idx, q in enumerate(gv.content.get("questions", [])):
            db.add(
                Question(
                    game_version_id=gv.id,
                    item_key=q["id"],
                    order_index=idx,
                    question_type=gtype,
                    prompt_text=q["question"],
                    options=q["options"],
                    answer_payload={"correct_option_index": q["correct_option_index"]},
                    explanation=q.get("explanation", ""),
                    evidence_ids=q.get("evidence_ids", []),
                )
            )
    elif gtype == "true_false":
        for idx, s in enumerate(gv.content.get("statements", [])):
            db.add(
                Question(
                    game_version_id=gv.id,
                    item_key=s["id"],
                    order_index=idx,
                    question_type=gtype,
                    prompt_text=s["statement"],
                    answer_payload={"correct_answer": bool(s["correct_answer"])},
                    explanation=s.get("explanation", ""),
                    evidence_ids=s.get("evidence_ids", []),
                )
            )
    elif gtype == "word_scramble":
        for idx, p in enumerate(gv.content.get("puzzles", [])):
            db.add(
                Question(
                    game_version_id=gv.id,
                    item_key=p["id"],
                    order_index=idx,
                    question_type=gtype,
                    prompt_text=p["hint"],
                    answer_payload={"answer": p["answer"], "scrambled": p["scrambled"]},
                    explanation=p.get("explanation", ""),
                    evidence_ids=p.get("evidence_ids", []),
                )
            )
    elif gtype == "matching":
        for idx, p in enumerate(gv.content.get("pairs", [])):
            db.add(
                Question(
                    game_version_id=gv.id,
                    item_key=p["id"],
                    order_index=idx,
                    question_type=gtype,
                    prompt_text=p["left"],
                    answer_payload={"right": p["right"]},
                    explanation=p.get("explanation", ""),
                    evidence_ids=p.get("evidence_ids", []),
                )
            )

    game.current_version_id = gv.id
    db.flush()
    return game, gv


def _game_stats_map(db: Session, game_ids: list[str]) -> dict[str, tuple[int, float]]:
    if not game_ids:
        return {}
    rows = db.execute(
        select(
            GameSession.game_id,
            func.count(GameSession.id),
            func.count(GameSession.id).filter(GameSession.status == "completed"),
        )
        .where(GameSession.game_id.in_(game_ids))
        .group_by(GameSession.game_id)
    ).all()
    return {gid: (int(total), round(comp / total, 3) if total else 0.0) for gid, total, comp in rows}


def list_games(
    db: Session,
    *,
    status: str | None = "published",
    category: str | None = None,
    difficulty: str | None = None,
    game_type: str | None = None,
    search: str | None = None,
    max_duration: int | None = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 20,
    user_id: str | None = None,
    guest_session_id: str | None = None,
) -> tuple[list[dict], int]:
    stmt = select(Game).where(Game.is_archived.is_(False))
    if status and status != "all":
        stmt = stmt.where(Game.status == status)
    if category:
        stmt = stmt.where(Game.category == category.lower())
    if difficulty:
        stmt = stmt.where(Game.difficulty == difficulty.lower())
    if game_type:
        stmt = stmt.where(Game.game_type == game_type.lower())
    if max_duration is not None:
        stmt = stmt.where(Game.estimated_duration_seconds <= max_duration)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Game.title.ilike(pattern), Game.description.ilike(pattern)))

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)

    if sort == "quality":
        stmt = stmt.order_by(Game.quality_score.desc().nullslast(), Game.created_at.desc())
    elif sort == "duration":
        stmt = stmt.order_by(Game.estimated_duration_seconds.asc(), Game.created_at.desc())
    else:
        stmt = stmt.order_by(Game.published_at.desc().nullslast(), Game.created_at.desc())

    offset = (max(1, page) - 1) * page_size
    games = db.scalars(stmt.offset(offset).limit(page_size)).all()
    if not games:
        return [], total

    gids = [g.id for g in games]
    stats_map = _game_stats_map(db, gids)

    bm_ids: set[str] = set()
    if user_id:
        bm_ids = set(
            db.scalars(select(Bookmark.game_id).where(Bookmark.user_id == user_id, Bookmark.game_id.in_(gids))).all()
        )
    elif guest_session_id:
        bm_ids = set(
            db.scalars(select(Bookmark.game_id).where(Bookmark.guest_session_id == guest_session_id, Bookmark.game_id.in_(gids))).all()
        )

    topic_map = {
        t.id: t.title
        for t in db.scalars(select(Topic).where(Topic.id.in_([g.topic_id for g in games if g.topic_id]))).all()
    }
    ver_map = {
        v.id: v
        for v in db.scalars(select(GameVersion).where(GameVersion.id.in_([g.current_version_id for g in games if g.current_version_id]))).all()
    }

    items = []
    for g in games:
        plays, comp_rate = stats_map.get(g.id, (0, 0.0))
        gv_obj = ver_map.get(g.current_version_id or "")
        items.append(
            {
                "id": g.id,
                "slug": g.slug,
                "title": g.title,
                "description": g.description,
                "game_type": g.game_type,
                "category": g.category,
                "difficulty": g.difficulty,
                "estimated_duration_seconds": g.estimated_duration_seconds,
                "status": g.status,
                "quality_score": g.quality_score,
                "is_fixture": g.is_fixture,
                "provider": gv_obj.provider if gv_obj else ("fixture" if g.is_fixture else "manual"),
                "model_id": gv_obj.model_id if gv_obj else None,
                "version_id": g.current_version_id,
                "version_number": gv_obj.version_number if gv_obj else None,
                "published_at": g.published_at,
                "created_at": g.created_at,
                "is_bookmarked": g.id in bm_ids,
                "plays_count": plays,
                "completion_rate": comp_rate,
                "topic_title": topic_map.get(g.topic_id or ""),
            }
        )
    return items, total


def get_game_detail(
    db: Session,
    game_id: str,
    *,
    include_answers: bool = False,
    allow_unpublished: bool = False,
    user_id: str | None = None,
    guest_session_id: str | None = None,
) -> dict:
    game = db.get(Game, game_id)
    if not game:
        raise NotFoundError("Game", game_id)
    if not allow_unpublished and game.status != "published":
        raise NotFoundError("Game", game_id)
    if not game.current_version_id:
        raise NotFoundError("GameVersion", game_id)
    gv = db.get(GameVersion, game.current_version_id)
    if not gv:
        raise NotFoundError("GameVersion", game.current_version_id)

    ev_rows = []
    for eid in (gv.evidence_ids or [])[:8]:
        ev = db.get(EvidenceSource, eid)
        if ev:
            ev_rows.append(
                {
                    "id": ev.id,
                    "title": ev.title,
                    "source_name": ev.source_name,
                    "source_url": ev.source_url,
                    "excerpt": ev.excerpt,
                    "is_fixture": ev.is_fixture,
                }
            )

    bm = False
    if user_id:
        bm = db.scalar(select(Bookmark.id).where(Bookmark.user_id == user_id, Bookmark.game_id == game.id)) is not None
    elif guest_session_id:
        bm = db.scalar(select(Bookmark.id).where(Bookmark.guest_session_id == guest_session_id, Bookmark.game_id == game.id)) is not None

    plays, comp_rate = _game_stats_map(db, [game.id]).get(game.id, (0, 0.0))
    topic = db.get(Topic, game.topic_id) if game.topic_id else None

    content = gv.content if include_answers else strip_answers_for_player(gv.content, seed_str=game.id)
    return {
        "id": game.id,
        "slug": game.slug,
        "title": game.title,
        "description": game.description,
        "game_type": game.game_type,
        "category": game.category,
        "difficulty": game.difficulty,
        "estimated_duration_seconds": game.estimated_duration_seconds,
        "status": game.status,
        "quality_score": game.quality_score,
        "is_fixture": game.is_fixture,
        "provider": gv.provider,
        "model_id": gv.model_id,
        "version_id": gv.id,
        "version_number": gv.version_number,
        "published_at": game.published_at,
        "created_at": game.created_at,
        "is_bookmarked": bm,
        "plays_count": plays,
        "completion_rate": comp_rate,
        "topic_title": topic.title if topic else None,
        "generation_reason": game.generation_reason,
        "content": content,
        "evidence_summary": ev_rows,
    }


def start_game_session(
    db: Session,
    game_id: str,
    *,
    user_id: str | None = None,
    guest_session_id: str | None = None,
    impression_id: str | None = None,
    is_replay: bool = False,
    provenance: str = "real",
) -> dict:
    game = db.get(Game, game_id)
    if not game or game.status != "published" or not game.current_version_id:
        raise NotFoundError("Published game", game_id)
    gv = db.get(GameVersion, game.current_version_id)
    if not gv:
        raise NotFoundError("GameVersion", game.current_version_id)

    total = _count_items(gv.content)
    session = GameSession(
        game_id=game.id,
        game_version_id=gv.id,
        user_id=user_id,
        guest_session_id=guest_session_id,
        impression_id=impression_id,
        status="in_progress",
        score=0,
        total_questions=total,
        submitted_answers={},
        is_replay=is_replay,
        provenance=provenance,
    )
    db.add(session)
    db.flush()

    # Log authoritative server-side start event (idempotent via session_id prefix)
    ev_type = "game_replayed" if is_replay else "game_started"
    db.add(
        PlayerEvent(
            event_id=f"srv-{ev_type}-{session.id}",
            event_type=ev_type,
            session_id=session.id,
            user_id=user_id,
            guest_session_id=guest_session_id,
            game_id=game.id,
            game_version_id=gv.id,
            impression_id=impression_id,
            provenance=provenance,
            event_metadata={"is_replay": is_replay},
            occurred_at=datetime.now(UTC),
        )
    )
    db.commit()
    db.refresh(session)

    safe_content = strip_answers_for_player(gv.content, seed_str=session.id)
    return {
        "session_id": session.id,
        "game_id": game.id,
        "game_version_id": gv.id,
        "total_questions": total,
        "content": safe_content,
        "started_at": session.started_at,
    }


def submit_session_answer(
    db: Session,
    session_id: str,
    *,
    item_id: str,
    answer: Any,
    user_id: str | None = None,
    guest_session_id: str | None = None,
) -> dict:
    session = db.get(GameSession, session_id)
    if not session:
        raise NotFoundError("GameSession", session_id)
    # Prevent modifying another user's session when authenticated
    if session.user_id and user_id and session.user_id != user_id:
        raise NotFoundError("GameSession", session_id)
    if session.status == "completed":
        raise ConflictError("Game session is already completed.")

    gv = db.get(GameVersion, session.game_version_id)
    if not gv:
        raise NotFoundError("GameVersion", session.game_version_id)

    gtype = gv.content.get("game_type")
    submitted = dict(session.submitted_answers or {})
    already_answered = item_id in submitted

    is_correct = False
    correct_answer: Any = None
    explanation = ""

    if gtype == "multiple_choice":
        target = next((q for q in gv.content.get("questions", []) if q["id"] == item_id), None)
        if not target:
            raise ValidationError(f"Unknown question item_id '{item_id}'.")
        correct_idx = int(target["correct_option_index"])
        correct_answer = correct_idx
        explanation = target.get("explanation", "")
        is_correct = isinstance(answer, int) and not isinstance(answer, bool) and answer == correct_idx

    elif gtype == "true_false":
        target = next((s for s in gv.content.get("statements", []) if s["id"] == item_id), None)
        if not target:
            raise ValidationError(f"Unknown statement item_id '{item_id}'.")
        correct_bool = bool(target["correct_answer"])
        correct_answer = correct_bool
        explanation = target.get("explanation", "")
        is_correct = isinstance(answer, bool) and answer is correct_bool

    elif gtype == "word_scramble":
        target = next((p for p in gv.content.get("puzzles", []) if p["id"] == item_id), None)
        if not target:
            raise ValidationError(f"Unknown puzzle item_id '{item_id}'.")
        correct_word = str(target["answer"])
        correct_answer = correct_word
        explanation = target.get("explanation", "")
        is_correct = normalize_answer(str(answer)) == normalize_answer(correct_word)

    elif gtype == "matching":
        target = next((p for p in gv.content.get("pairs", []) if p["id"] == item_id), None)
        if not target:
            raise ValidationError(f"Unknown pair item_id '{item_id}'.")
        expected_right = str(target["right"])
        correct_answer = expected_right
        explanation = target.get("explanation", "")
        submitted_text = answer.get("right_text", "") if isinstance(answer, dict) else str(answer)
        is_correct = submitted_text.strip().lower() == expected_right.strip().lower()
    else:
        raise ValidationError(f"Unsupported game type '{gtype}'.")

    if not already_answered:
        submitted[item_id] = {
            "submitted": answer,
            "is_correct": is_correct,
            "correct_answer": correct_answer,
            "explanation": explanation,
        }
        session.submitted_answers = submitted
        session.score = sum(1 for v in submitted.values() if v.get("is_correct"))

        db.add(
            PlayerEvent(
                event_id=f"srv-ans-{session.id}-{item_id}",
                event_type="question_answered",
                session_id=session.id,
                user_id=session.user_id,
                guest_session_id=session.guest_session_id,
                game_id=session.game_id,
                game_version_id=session.game_version_id,
                impression_id=session.impression_id,
                provenance=session.provenance,
                event_metadata={"item_id": item_id, "is_correct": is_correct},
                occurred_at=datetime.now(UTC),
            )
        )
        db.commit()
        db.refresh(session)

    return {
        "item_id": item_id,
        "is_correct": submitted[item_id]["is_correct"],
        "correct_answer": submitted[item_id]["correct_answer"],
        "explanation": submitted[item_id]["explanation"],
        "current_score": session.score,
        "answered_count": len(submitted),
        "total_questions": session.total_questions,
    }


def complete_game_session(
    db: Session,
    session_id: str,
    *,
    duration_ms: int | None = None,
    user_id: str | None = None,
) -> dict:
    session = db.get(GameSession, session_id)
    if not session:
        raise NotFoundError("GameSession", session_id)
    if session.user_id and user_id and session.user_id != user_id:
        raise NotFoundError("GameSession", session_id)

    gv = db.get(GameVersion, session.game_version_id)
    if not gv:
        raise NotFoundError("GameVersion", session.game_version_id)

    now = datetime.now(UTC)
    if session.status != "completed":
        started = session.started_at
        if started.tzinfo is None:
            started = started.replace(tzinfo=UTC)
        computed_ms = int((now - started).total_seconds() * 1000)
        session.duration_ms = duration_ms if duration_ms is not None else max(500, computed_ms)
        session.status = "completed"
        session.completed_at = now

        db.add(
            PlayerEvent(
                event_id=f"srv-comp-{session.id}",
                event_type="game_completed",
                session_id=session.id,
                user_id=session.user_id,
                guest_session_id=session.guest_session_id,
                game_id=session.game_id,
                game_version_id=session.game_version_id,
                impression_id=session.impression_id,
                provenance=session.provenance,
                event_metadata={
                    "duration_ms": session.duration_ms,
                    "score": session.score,
                    "total_questions": session.total_questions,
                },
                occurred_at=now,
            )
        )
        db.commit()
        db.refresh(session)

    # Build full explanation review items
    submitted = session.submitted_answers or {}
    review_items: list[dict] = []
    gtype = gv.content.get("game_type")
    if gtype == "multiple_choice":
        for q in gv.content.get("questions", []):
            sub = submitted.get(q["id"], {})
            idx = q["correct_option_index"]
            review_items.append(
                {
                    "item_id": q["id"],
                    "prompt": q["question"],
                    "correct_label": q["options"][idx],
                    "is_correct": bool(sub.get("is_correct", False)),
                    "explanation": q.get("explanation", ""),
                }
            )
    elif gtype == "true_false":
        for s in gv.content.get("statements", []):
            sub = submitted.get(s["id"], {})
            review_items.append(
                {
                    "item_id": s["id"],
                    "prompt": s["statement"],
                    "correct_label": "True" if s["correct_answer"] else "False",
                    "is_correct": bool(sub.get("is_correct", False)),
                    "explanation": s.get("explanation", ""),
                }
            )
    elif gtype == "word_scramble":
        for p in gv.content.get("puzzles", []):
            sub = submitted.get(p["id"], {})
            review_items.append(
                {
                    "item_id": p["id"],
                    "prompt": p["hint"],
                    "correct_label": p["answer"],
                    "is_correct": bool(sub.get("is_correct", False)),
                    "explanation": p.get("explanation", ""),
                }
            )
    elif gtype == "matching":
        for p in gv.content.get("pairs", []):
            sub = submitted.get(p["id"], {})
            review_items.append(
                {
                    "item_id": p["id"],
                    "prompt": p["left"],
                    "correct_label": p["right"],
                    "is_correct": bool(sub.get("is_correct", False)),
                    "explanation": p.get("explanation", ""),
                }
            )

    total = max(1, session.total_questions)
    return {
        "session_id": session.id,
        "status": session.status,
        "score": session.score,
        "total_questions": session.total_questions,
        "accuracy_pct": round((session.score / total) * 100.0, 1),
        "duration_ms": session.duration_ms or 0,
        "review_items": review_items,
        "completed_at": session.completed_at or now,
    }


def toggle_bookmark(
    db: Session,
    game_id: str,
    *,
    add: bool,
    user_id: str | None = None,
    guest_session_id: str | None = None,
) -> dict:
    game = db.get(Game, game_id)
    if not game:
        raise NotFoundError("Game", game_id)
    if user_id:
        existing = db.scalar(
            select(Bookmark).where(Bookmark.user_id == user_id, Bookmark.game_id == game_id)
        )
    else:
        existing = db.scalar(
            select(Bookmark).where(
                Bookmark.guest_session_id == guest_session_id, Bookmark.game_id == game_id
            )
        )
    if add and not existing:
        db.add(Bookmark(user_id=user_id, guest_session_id=guest_session_id, game_id=game_id))
        if game.current_version_id:
            db.add(
                PlayerEvent(
                    event_id=f"srv-bm-{uuid.uuid4()}",
                    event_type="game_bookmarked",
                    user_id=user_id,
                    guest_session_id=guest_session_id,
                    game_id=game_id,
                    game_version_id=game.current_version_id,
                    provenance="real",
                    occurred_at=datetime.now(UTC),
                )
            )
        db.commit()
    elif not add and existing:
        db.delete(existing)
        db.commit()
    return {"game_id": game_id, "bookmarked": add}


def build_profile_summary(
    db: Session, *, user: User | None = None, guest_session_id: str | None = None
) -> dict:
    if user:
        sessions = db.scalars(
            select(GameSession)
            .where(GameSession.user_id == user.id)
            .order_by(GameSession.started_at.desc())
            .limit(25)
        ).all()
        bookmarks = list(
            db.scalars(select(Bookmark.game_id).where(Bookmark.user_id == user.id)).all()
        )
        pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
        pref_cats = list(pref.preferred_categories or []) if pref else []
    elif guest_session_id:
        sessions = db.scalars(
            select(GameSession)
            .where(GameSession.guest_session_id == guest_session_id)
            .order_by(GameSession.started_at.desc())
            .limit(25)
        ).all()
        bookmarks = list(
            db.scalars(
                select(Bookmark.game_id).where(Bookmark.guest_session_id == guest_session_id)
            ).all()
        )
        pref_cats = []
    else:
        sessions = []
        bookmarks = []
        pref_cats = []

    games_map = {
        g.id: g
        for g in db.scalars(
            select(Game).where(Game.id.in_([s.game_id for s in sessions]))
        ).all()
    } if sessions else {}

    completed = [s for s in sessions if s.status == "completed"]
    avg_pct = (
        round(
            sum((s.score / max(1, s.total_questions)) * 100.0 for s in completed) / len(completed),
            1,
        )
        if completed
        else 0.0
    )
    distinct_cats = {games_map[s.game_id].category for s in completed if s.game_id in games_map}
    perfect_runs = sum(1 for s in completed if s.total_questions > 0 and s.score == s.total_questions)

    achievements = [
        {
            "code": "first_finish",
            "title": "First Loop",
            "description": "Complete your first interactive game.",
            "earned": len(completed) >= 1,
            "progress": f"{min(1, len(completed))}/1",
        },
        {
            "code": "perfect_score",
            "title": "Zero Misses",
            "description": "Finish any game with 100% accuracy.",
            "earned": perfect_runs >= 1,
            "progress": f"{min(1, perfect_runs)}/1",
        },
        {
            "code": "explorer_three",
            "title": "Cross-Domain Player",
            "description": "Complete games across 3 distinct categories.",
            "earned": len(distinct_cats) >= 3,
            "progress": f"{min(3, len(distinct_cats))}/3",
        },
        {
            "code": "streak_five",
            "title": "Consistent Challenger",
            "description": "Complete 5 games on DubLoop.",
            "earned": len(completed) >= 5,
            "progress": f"{min(5, len(completed))}/5",
        },
    ]

    history = [
        {
            "session_id": s.id,
            "game_id": s.game_id,
            "game_title": games_map[s.game_id].title if s.game_id in games_map else "Game",
            "game_type": games_map[s.game_id].game_type if s.game_id in games_map else "unknown",
            "category": games_map[s.game_id].category if s.game_id in games_map else "general",
            "difficulty": games_map[s.game_id].difficulty if s.game_id in games_map else "medium",
            "score": s.score,
            "total_questions": s.total_questions,
            "status": s.status,
            "duration_ms": s.duration_ms,
            "started_at": s.started_at,
            "completed_at": s.completed_at,
        }
        for s in sessions
    ]

    return {
        "user": None if not user else {
            "id": user.id,
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at,
            "preferences": {
                "preferred_categories": pref_cats,
                "preferred_difficulty": pref.preferred_difficulty if pref else "mixed",
                "preferred_game_types": list(pref.preferred_game_types or []) if pref else [],
                "sound_enabled": pref.sound_enabled if pref else True,
                "reduced_motion": pref.reduced_motion if pref else False,
            },
        },
        "is_guest": user is None,
        "games_played": len(sessions),
        "games_completed": len(completed),
        "average_score_pct": avg_pct,
        "preferred_categories": pref_cats or sorted(distinct_cats),
        "bookmarked_game_ids": bookmarks,
        "recent_history": history,
        "achievements": achievements,
    }
