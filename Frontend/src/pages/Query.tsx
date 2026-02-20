import { useState, useRef, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Textarea } from "@/components/ui/textarea";
import { Skeleton } from "@/components/ui/skeleton";
import { queryApi } from "@/lib/api";
import { Send, ChevronDown, FileText, Loader2 } from "lucide-react";

interface Citation {
  document_name?: string;
  page?: number;
  excerpt?: string;
  relevance_score?: number;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  confidence?: string;
}

export default function Query() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const question = input.trim();
    if (!question || streaming) return;

    setMessages((prev) => [...prev, { role: "user", content: question }]);
    setInput("");
    setStreaming(true);

    // Add placeholder assistant message
    setMessages((prev) => [...prev, { role: "assistant", content: "" }]);

    try {
      const response = await queryApi.stream(question);
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let content = "";
      let citations: Citation[] = [];
      let confidence = "";

      if (reader) {
        let buffer = "";
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() || "";

          for (const line of lines) {
            if (!line.startsWith("data: ")) continue;
            try {
              const event = JSON.parse(line.slice(6));
              if (event.type === "token") {
                content += event.data;
                setMessages((prev) => {
                  const updated = [...prev];
                  updated[updated.length - 1] = { role: "assistant", content, citations, confidence };
                  return updated;
                });
              } else if (event.type === "citation") {
                const cite = typeof event.data === "string" ? JSON.parse(event.data) : event.data;
                citations = [...citations, cite];
              } else if (event.type === "done") {
                if (event.confidence) confidence = event.confidence;
              }
            } catch {}
          }
        }
      }

      // Final update
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = { role: "assistant", content, citations, confidence };
        return updated;
      });
    } catch {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = { role: "assistant", content: "Failed to get a response. Please try again." };
        return updated;
      });
    } finally {
      setStreaming(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="flex h-[calc(100vh-5rem)] flex-col">
      <div className="mb-4">
        <h1 className="text-2xl font-semibold tracking-tight">Query</h1>
        <p className="text-muted-foreground">Ask questions about your documents</p>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto pb-4">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center text-muted-foreground">
            <FileText className="mb-3 h-12 w-12 opacity-30" />
            <p className="text-lg font-medium">Ask a question</p>
            <p className="text-sm">Your AI-powered answers will appear here</p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[80%] space-y-2 ${msg.role === "user" ? "text-right" : ""}`}>
              <div
                className={`inline-block rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "bg-primary text-primary-foreground"
                    : "bg-card border text-card-foreground"
                }`}
              >
                {msg.content || (streaming && i === messages.length - 1 ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : null)}
              </div>

              {msg.confidence && (
                <div>
                  <Badge
                    variant={msg.confidence === "high" ? "default" : msg.confidence === "medium" ? "secondary" : "outline"}
                    className="text-xs capitalize"
                  >
                    {msg.confidence} confidence
                  </Badge>
                </div>
              )}

              {msg.citations && msg.citations.length > 0 && (
                <Collapsible>
                  <CollapsibleTrigger asChild>
                    <Button variant="ghost" size="sm" className="gap-1 text-xs text-muted-foreground">
                      <ChevronDown className="h-3 w-3" />
                      {msg.citations.length} citation{msg.citations.length > 1 ? "s" : ""}
                    </Button>
                  </CollapsibleTrigger>
                  <CollapsibleContent className="space-y-2 pt-1">
                    {msg.citations.map((cite, j) => (
                      <Card key={j} className="text-left">
                        <CardContent className="p-3 text-xs">
                          <div className="flex items-center justify-between">
                            <span className="font-medium">{cite.document_name || "Document"}</span>
                            {cite.relevance_score !== undefined && (
                              <Badge variant="outline" className="text-[10px]">
                                {(cite.relevance_score * 100).toFixed(0)}%
                              </Badge>
                            )}
                          </div>
                          {cite.page !== undefined && (
                            <p className="mt-1 text-muted-foreground">Page {cite.page}</p>
                          )}
                          {cite.excerpt && (
                            <p className="mt-1 line-clamp-3 text-muted-foreground italic">"{cite.excerpt}"</p>
                          )}
                        </CardContent>
                      </Card>
                    ))}
                  </CollapsibleContent>
                </Collapsible>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="flex items-end gap-2 border-t pt-4">
        <Textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your documents..."
          className="min-h-[44px] max-h-[120px] resize-none"
          rows={1}
        />
        <Button type="submit" size="icon" disabled={!input.trim() || streaming} className="h-11 w-11 shrink-0">
          <Send className="h-4 w-4" />
        </Button>
      </form>
    </div>
  );
}
