import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bot, ChevronRight, HelpCircle, Send, Sparkles, X } from "lucide-react";
import { apiFetch } from "../lib/api";
import { NavKey, useAppStore } from "../store/useAppStore";

interface FaqMatch {
  id: string;
  category: string;
  question: string;
  answer: string;
  related_nav?: NavKey | null;
  related_label?: string | null;
  score: number;
}

interface FaqAskResponse {
  question: string;
  answer: string;
  confidence: string;
  engine: string;
  mode: string;
  matched_faqs: FaqMatch[];
  suggested_questions: string[];
  timestamp: string;
}

interface FaqTopic {
  id: string;
  category: string;
  question: string;
  answer: string;
  related_nav?: NavKey | null;
  related_label?: string | null;
}

interface ChatEntry {
  id: string;
  role: "user" | "assistant";
  text: string;
  engine?: string;
  relatedNav?: NavKey | null;
  relatedLabel?: string | null;
  suggestions?: string[];
}

const STARTER_QUESTIONS = [
  "Why does some data say Delayed or Unavailable?",
  "What is the difference between Investment Mode and Trading Mode?",
  "Why do Backtesting and Portfolio ask me to Sign In?",
  "Is this AI FAQ Assistant free and local?",
];

export function FaqAssistantWidget() {
  const { experienceMode, setActiveNav } = useAppStore();
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState<"chat" | "browse">("chat");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [activeEngine, setActiveEngine] = useState("local_faq_nlp");
  const [messages, setMessages] = useState<ChatEntry[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Hi! I'm TrendNew's free local FAQ Assistant. Ask me anything about market data freshness, bonds/ETFs/stocks, indicators, or how to use TrendNew.",
      engine: "local_faq_nlp",
      suggestions: STARTER_QUESTIONS,
    },
  ]);

  const topicsQ = useQuery({
    queryKey: ["faq-topics", experienceMode],
    queryFn: () => apiFetch(`/faq/topics?mode=${experienceMode}`),
    enabled: open && tab === "browse",
  });

  async function askQuestion(qText: string) {
    const trimmed = qText.trim();
    if (!trimmed || loading) return;

    const userMsg: ChatEntry = {
      id: `u-${Date.now()}`,
      role: "user",
      text: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setTab("chat");
    setLoading(true);

    try {
      const res: FaqAskResponse = await apiFetch("/faq/ask", {
        method: "POST",
        body: JSON.stringify({
          question: trimmed,
          mode: experienceMode,
          use_local_llm: true,
        }),
      });
      setActiveEngine(res.engine);
      const topMatch = res.matched_faqs?.[0];
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          text: res.answer,
          engine: res.engine,
          relatedNav: topMatch?.related_nav ?? null,
          relatedLabel: topMatch?.related_label ?? null,
          suggestions: res.suggested_questions,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          text: err?.message || "Unable to reach the local FAQ service. Please check that the backend is running.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  const topics: FaqTopic[] = topicsQ.data?.topics ?? [];

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col items-end gap-2">
      {open && (
        <div className="flex h-[480px] w-[360px] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-xl border border-slate-700 bg-slate-900 shadow-2xl">
          {/* Header */}
          <div className="flex items-center justify-between border-b border-slate-800 bg-slate-950/90 px-3.5 py-2.5">
            <div className="flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-sky-600/20 text-sky-400">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <div className="text-xs font-semibold text-slate-100">TrendNew FAQ AI</div>
                <div className="flex items-center gap-1 text-[10px] text-emerald-400">
                  <Sparkles className="h-2.5 w-2.5" />
                  <span>{activeEngine === "local_ollama" ? "Free • Local Ollama" : "Free • Local NLP"}</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                onClick={() => setTab(tab === "chat" ? "browse" : "chat")}
                className="rounded border border-slate-700 px-2 py-0.5 text-[10px] font-medium text-slate-300 hover:bg-slate-800"
              >
                {tab === "chat" ? "Browse FAQs" : "Back to Chat"}
              </button>
              <button
                onClick={() => setOpen(false)}
                aria-label="Close FAQ Assistant"
                className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Body */}
          {tab === "browse" ? (
            <div className="flex-1 overflow-y-auto p-3 space-y-2">
              {topicsQ.isLoading && (
                <div className="text-xs text-slate-400">Loading FAQ topics...</div>
              )}
              {topics.map((topic) => (
                <button
                  key={topic.id}
                  onClick={() => askQuestion(topic.question)}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950/60 p-2.5 text-left transition hover:border-sky-500/40 hover:bg-slate-800/60"
                >
                  <div className="text-[10px] font-mono uppercase tracking-wider text-sky-400">
                    {topic.category}
                  </div>
                  <div className="mt-0.5 text-xs font-medium text-slate-200">
                    {topic.question}
                  </div>
                </button>
              ))}
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto p-3 space-y-3">
              {messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
                >
                  <div
                    className={`max-w-[90%] rounded-lg px-3 py-2 text-xs leading-relaxed ${
                      m.role === "user"
                        ? "bg-sky-600 text-white"
                        : "border border-slate-800 bg-slate-950/80 text-slate-200"
                    }`}
                  >
                    <p>{m.text}</p>
                    {m.relatedNav && m.relatedLabel && (
                      <button
                        onClick={() => {
                          setActiveNav(m.relatedNav!);
                          setOpen(false);
                        }}
                        className="mt-2 inline-flex items-center gap-1 rounded bg-sky-600/20 px-2 py-1 text-[11px] font-medium text-sky-300 hover:bg-sky-600/30"
                      >
                        <span>{m.relatedLabel}</span>
                        <ChevronRight className="h-3 w-3" />
                      </button>
                    )}
                  </div>
                  {m.suggestions && m.suggestions.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {m.suggestions.map((s) => (
                        <button
                          key={s}
                          onClick={() => askQuestion(s)}
                          className="rounded-full border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-[10px] text-slate-300 hover:border-sky-500 hover:text-sky-300"
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))}
              {loading && (
                <div className="text-xs text-slate-400">Searching local FAQ knowledge base...</div>
              )}
            </div>
          )}

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              askQuestion(input);
            }}
            className="flex items-center gap-2 border-t border-slate-800 bg-slate-950/90 p-2.5"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a TrendNew FAQ question..."
              className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || input.trim().length < 2}
              aria-label="Send FAQ question"
              className="rounded-lg bg-sky-600 p-2 text-white hover:bg-sky-500 disabled:opacity-40"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      )}

      {/* Floating Toggle Button */}
      <button
        onClick={() => setOpen((v) => !v)}
        aria-label="Open TrendNew Free AI FAQ Assistant"
        className="flex items-center gap-2 rounded-full border border-sky-500/40 bg-slate-900/95 px-4 py-2.5 text-xs font-semibold text-sky-300 shadow-lg backdrop-blur hover:border-sky-400 hover:bg-slate-800"
      >
        <HelpCircle className="h-4 w-4 text-sky-400" />
        <span>FAQ AI Help</span>
      </button>
    </div>
  );
}
