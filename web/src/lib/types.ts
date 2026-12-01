export type Status =
  | "answered"
  | "needs_clarification"
  | "abstain"
  | "awaiting_approval"
  | "ticket_created"
  | "blocked";

export type Citation = { document_id: string; page: number; element_id: string };

export type ProposedAction = {
  kind: "create_ticket";
  pending_id: string;
  equipment_id: string;
  title: string;
  description: string;
  content_hash: string;
};

export type StructuredAnswer = {
  status: Status;
  answer: string;
  observations: string[];
  citations: Citation[];
  uncertainties: string[];
  clarification_question: string | null;
  proposed_action: ProposedAction | null;
  ticket: { ticket_id?: string; status?: string; duplicate?: boolean } | null;
  versions: Record<string, unknown>;
  budgets: { mcp_calls?: number; model_calls?: number; elapsed_s?: number };
};

export type Health = {
  status: string;
  documents: number;
  elements: number;
  versions: Record<string, unknown>;
};

export type Intervention = { date: string; kind: string; note: string };
export type History = { equipment_id: string; interventions: Intervention[] };
export type OpenTickets = {
  equipment_id: string;
  tickets: { ticket_id: string; title: string; created_at: string }[];
};

export type Turn = {
  id: string;
  question: string;
  photo?: { url: string; name: string };
  state: "loading" | "done" | "error";
  result?: StructuredAnswer;
  error?: string;
  /** Brouillon de ticket annulé par l'utilisateur. */
  cancelled?: boolean;
  /** Action en cours sur le brouillon (approbation / annulation). */
  busy?: "approve" | "cancel";
  actionError?: string;
};
