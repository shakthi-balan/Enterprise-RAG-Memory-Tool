import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { getBaseUrl, setBaseUrl } from "@/lib/api";
import { useToast } from "@/hooks/use-toast";
import { Save } from "lucide-react";

export default function SettingsPage() {
  const [url, setUrl] = useState(getBaseUrl());
  const { toast } = useToast();

  const handleSave = () => {
    setBaseUrl(url);
    toast({ title: "API URL updated", description: "Reload the page to apply changes." });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="text-muted-foreground">Configure your application</p>
      </div>
      <Card className="max-w-lg">
        <CardHeader>
          <CardTitle className="text-base">API Configuration</CardTitle>
          <CardDescription>Set the base URL for your backend API</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="api-url">Base URL</Label>
            <Input id="api-url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="http://localhost:8000" />
          </div>
          <Button onClick={handleSave} className="gap-2">
            <Save className="h-4 w-4" /> Save
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
