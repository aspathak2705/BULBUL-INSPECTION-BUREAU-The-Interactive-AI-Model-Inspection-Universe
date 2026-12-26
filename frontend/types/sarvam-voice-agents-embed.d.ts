declare module "@sarvam/voice-agents-embed" {
  export interface SarvamWidgetConfig {
    apiKey: string;
    orgId: string;
    workspaceId: string;
    appId: string;
    userId?: string;
    buttonText?: string;
    title?: string;
    buttonColor?: string;
    textColor?: string;
    position?: "bottom-right" | "bottom-left" | "top-right" | "top-left";
    onConnect?: () => void;
    onDisconnect?: () => void;
    onError?: (error: string) => void;
  }

  export function initSarvamWidget(containerId: string, config: SarvamWidgetConfig): void;
}
