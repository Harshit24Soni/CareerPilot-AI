import React from "react";
import { ErrorState } from "@/components/ui/states";

interface ErrorBoundaryProps {
  children: React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  errorMessage: string;
}

export class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, errorMessage: "" };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      errorMessage:
        error.message || "An unexpected error occurred while rendering this view.",
    };
  }

  override componentDidCatch(error: Error, info: React.ErrorInfo): void {
    console.error("CareerPilot UI ErrorBoundary caught:", error, info);
  }

  private handleReset = (): void => {
    this.setState({ hasError: false, errorMessage: "" });
  };

  override render(): React.ReactNode {
    if (this.state.hasError) {
      return (
        <div className="mx-auto max-w-2xl p-6">
          <ErrorState
            title="Unexpected interface error"
            message={this.state.errorMessage}
            onRetry={this.handleReset}
          />
        </div>
      );
    }

    return this.props.children;
  }
}
