import type { LucideIcon } from "lucide-react";
import { Link } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button-variants";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EmptyState } from "@/components/ui/states";

export interface PagePlaceholderProps {
  title: string;
  description: string;
  phaseLabel: string;
  endpointHint: string;
  icon: LucideIcon;
  secondaryLink?: {
    label: string;
    to: string;
  };
}

export function PagePlaceholder({
  title,
  description,
  phaseLabel,
  endpointHint,
  icon,
  secondaryLink,
}: PagePlaceholderProps) {
  return (
    <div className="space-y-6" data-testid="page-placeholder">
      <Card>
        <CardHeader className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-1">
            <CardTitle>{title}</CardTitle>
            <CardDescription>{description}</CardDescription>
          </div>
          <Badge variant="secondary">{phaseLabel}</Badge>
        </CardHeader>
        <CardContent>
          <p className="text-xs text-muted-foreground">
            Connected API contract: <code className="font-mono">{endpointHint}</code>
          </p>
        </CardContent>
      </Card>

      <EmptyState
        icon={icon}
        title={`${title} is ready for live integration`}
        description="No synthetic or demonstration records are displayed. Real records will appear once the corresponding backend module is active."
        action={
          secondaryLink ? (
            <Link
              to={secondaryLink.to}
              className={buttonVariants({ variant: "outline", size: "sm" })}
            >
              {secondaryLink.label}
            </Link>
          ) : undefined
        }
      />
    </div>
  );
}
