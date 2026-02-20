import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { documentsApi } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ArrowLeft, Trash2 } from "lucide-react";
import { useToast } from "@/hooks/use-toast";

export default function DocumentDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { toast } = useToast();
  const [doc, setDoc] = useState<any>(null);
  const [entities, setEntities] = useState<any[]>([]);
  const [relationships, setRelationships] = useState<any[]>([]);
  const [embeddingStatus, setEmbeddingStatus] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    Promise.allSettled([
      documentsApi.get(id).then((r) => setDoc(r.data)),
      documentsApi.getEntities(id).then((r) => setEntities(r.data?.entities || [])).catch(() => {}),
      documentsApi.getRelationships(id).then((r) => setRelationships(r.data?.relationships || [])).catch(() => {}),
      documentsApi.getEmbeddingsStatus(id).then((r) => setEmbeddingStatus(r.data)).catch(() => {}),
    ]).finally(() => setLoading(false));
  }, [id]);

  const handleDelete = async () => {
    if (!id) return;
    try {
      await documentsApi.delete(id);
      toast({ title: "Document deleted" });
      navigate("/documents");
    } catch (err: any) {
      toast({ title: "Delete failed", description: err.response?.data?.detail, variant: "destructive" });
    }
  };

  if (loading) return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-48" />
      <Skeleton className="h-64 w-full" />
    </div>
  );

  if (!doc) return <p className="text-muted-foreground">Document not found.</p>;

  const embeddingPct = embeddingStatus
    ? Math.round((embeddingStatus.completed_chunks / Math.max(embeddingStatus.total_chunks, 1)) * 100)
    : null;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate("/documents")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div className="flex-1">
          <h1 className="text-2xl font-semibold tracking-tight">{doc.filename || doc.name}</h1>
          <Badge className="mt-1 capitalize">{doc.status}</Badge>
        </div>
        {user?.role === "admin" && (
          <Button variant="destructive" size="sm" onClick={handleDelete} className="gap-2">
            <Trash2 className="h-4 w-4" /> Delete
          </Button>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card>
          <CardHeader><CardTitle className="text-sm text-muted-foreground">Metadata</CardTitle></CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div className="flex justify-between"><span className="text-muted-foreground">Type</span><span>{doc.file_type}</span></div>
            <div className="flex justify-between"><span className="text-muted-foreground">Size</span><span>{doc.file_size ? `${(doc.file_size / 1024).toFixed(1)} KB` : "—"}</span></div>
            <div className="flex justify-between"><span className="text-muted-foreground">Created</span><span>{doc.created_at ? new Date(doc.created_at).toLocaleString() : "—"}</span></div>
          </CardContent>
        </Card>

        {embeddingPct !== null && (
          <Card>
            <CardHeader><CardTitle className="text-sm text-muted-foreground">Embedding Progress</CardTitle></CardHeader>
            <CardContent className="space-y-2">
              <Progress value={embeddingPct} className="h-2" />
              <p className="text-xs text-muted-foreground">{embeddingStatus.completed_chunks}/{embeddingStatus.total_chunks} chunks</p>
            </CardContent>
          </Card>
        )}
      </div>

      {entities.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-sm text-muted-foreground">Entities</CardTitle></CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {entities.map((e, i) => (
              <Badge key={i} variant="secondary">{e.name || e.text || JSON.stringify(e)}</Badge>
            ))}
          </CardContent>
        </Card>
      )}

      {relationships.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-sm text-muted-foreground">Relationships</CardTitle></CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Source</TableHead>
                  <TableHead>Relationship</TableHead>
                  <TableHead>Target</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {relationships.map((r, i) => (
                  <TableRow key={i}>
                    <TableCell>{r.source}</TableCell>
                    <TableCell className="text-muted-foreground">{r.relationship || r.type}</TableCell>
                    <TableCell>{r.target}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
