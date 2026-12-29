import { apiRequest, getGuestToken } from "@/services/api-client";
import { createUuid } from "@/utils/cn";

export type PlayerEventType =
  | "game_impression"
  | "game_started"
  | "question_answered"
  | "game_completed"
  | "game_skipped"
  | "game_abandoned"
  | "game_replayed"
  | "game_liked"
  | "game_disliked"
  | "game_bookmarked"
  | "game_shared";

export interface QueuedEvent {
  event_id: string;
  event_type: PlayerEventType;
  game_id: string;
  game_version_id?: string | null;
  impression_id?: string | null;
  session_id?: string | null;
  occurred_at: string;
  metadata?: Record<string, unknown>;
}

const MAX_QUEUE_SIZE = 100;
let queue: QueuedEvent[] = [];
let flushTimer: ReturnType<typeof setTimeout> | null = null;
let flushing = false;

export const eventsService = {
  track(input: Omit<QueuedEvent, "event_id" | "occurred_at">) {
    const ev: QueuedEvent = {
      ...input,
      event_id: createUuid(),
      occurred_at: new Date().toISOString(),
    };
    if (queue.length >= MAX_QUEUE_SIZE) {
      queue.shift();
    }
    queue.push(ev);
    if (!flushTimer) {
      flushTimer = setTimeout(() => {
        flushTimer = null;
        void eventsService.flush();
      }, 1500);
    }
  },
  async flush(): Promise<void> {
    if (flushing || queue.length === 0) return;
    flushing = true;
    const batch = queue.splice(0, 50);
    try {
      await apiRequest("/events/batch", {
        method: "POST",
        body: JSON.stringify({
          events: batch,
          guest_session_token: getGuestToken(),
        }),
      });
    } catch {
      // Bounded retry: re-queue up to max capacity on transient failure
      queue = [...batch, ...queue].slice(-MAX_QUEUE_SIZE);
    } finally {
      flushing = false;
    }
  },
};
