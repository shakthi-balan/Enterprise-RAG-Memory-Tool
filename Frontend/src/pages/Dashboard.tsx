import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { healthApi, documentsApi } from "@/lib/api";
import { FileText, MessageSquare, Activity, Upload } from "lucide-react";

interface HealthData {
  status: string;
  database: string;
  vector_store: string;
  graph_database: string;
}

export default function Dashboard() {
  const [health, setHealth] = useState<HealthData | null>(null);
  const [docCount, setDocCount] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.allSettled([
      healthApi.check().then((r) => setHealth(r.data)),
      documentsApi.list({ limit: 1 }).then((r) => {
        const data = r.data;
        setDocCount(data.total ?? data.length ?? 0);
      }),
    ]).finally(() => setLoading(false));
  }, []);

  const statusColor = (s?: string) =>
    s === "healthy" || s === "connected" ? "bg-[hsl(var(--success))]" : s === "degraded" ? "bg-[hsl(var(--warning))]" : "bg-destructive";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground">System overview and quick actions</p>
      </div>

      {/* Health */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {loading ? (
          Array.from({ length: 4 }).map((_, i) => (
            <Card key={i}><CardContent className="p-6"><Skeleton className="h-16 w-full" /></CardContent></Card>
          ))
        ) : (
          <>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">System</CardTitle>
                <Activity className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2">
                  <div className={`h-2.5 w-2.5 rounded-full ${statusColor(health?.status)}`} />
                  <span className="text-lg font-semibold capitalize">{health?.status || "Unknown"}</span>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">Database</CardTitle>
              </CardHeader>
              <CardContent>
                <Badge variant={health?.database === "connected" ? "default" : "destructive"} className="capitalize">
                  {health?.database || "unknown"}
                </Badge>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">Vector Store</CardTitle>
              </CardHeader>
              <CardContent>
                <Badge variant={health?.vector_store === "connected" ? "default" : "secondary"} className="capitalize">
                  {health?.vector_store || "unknown"}
                </Badge>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">Documents</CardTitle>
                <FileText className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <span className="text-2xl font-bold">{docCount ?? "—"}</span>
              </CardContent>
            </Card>
          </>
        )}
      </div>

      {/* Quick Actions */}
      <div className="flex flex-wrap gap-3">
        <Button asChild>
          <Link to="/documents" className="gap-2">
            <Upload className="h-4 w-4" /> Upload Document
          </Link>
        </Button>
        <Button variant="outline" asChild>
          <Link to="/query" className="gap-2">
            <MessageSquare className="h-4 w-4" /> Ask a Question
          </Link>
        </Button>
      </div>
    </div>
  );
}
