import React, { useEffect, useRef, useState } from "react";

interface GoogleLoginProps {
  onSuccess: (credential: string) => void;
  onError?: (err: any) => void;
}

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: any) => void;
          renderButton: (element: HTMLElement, config: any) => void;
          prompt: () => void;
          cancel: () => void;
        };
      };
    };
  }
}

export const GoogleLogin: React.FC<GoogleLoginProps> = ({ onSuccess, onError }) => {
  const buttonRef = useRef<HTMLDivElement>(null);
  const isInitialized = useRef(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadGoogleScript = (): Promise<void> => {
      return new Promise((resolve, reject) => {
        // Check if script already exists
        const existingScript = document.getElementById("google-identity-script");
        if (existingScript) {
          resolve();
          return;
        }

        const script = document.createElement("script");
        script.src = "https://accounts.google.com/gsi/client";
        script.async = true;
        script.defer = true;
        script.id = "google-identity-script";
        
        script.onload = () => {
          console.log("Google Identity Services script loaded");
          resolve();
        };
        
        script.onerror = (error) => {
          console.error("Failed to load Google Identity Services", error);
          reject(new Error("Failed to load Google Identity Services"));
        };
        
        document.head.appendChild(script);
      });
    };

    const initializeGoogle = async () => {
      if (isInitialized.current) return;

      try {
        setIsLoading(true);
        setError(null);

        const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
        
        // Check if client ID is configured
        if (!clientId) {
          const errorMsg = "Google Sign-In is not configured. Please contact your administrator.";
          console.warn("Google Client ID not configured. Please set VITE_GOOGLE_CLIENT_ID in your environment variables.");
          setError(errorMsg);
          setIsLoading(false);
          return;
        }

        // Validate client ID format
        if (!clientId.includes('.apps.googleusercontent.com')) {
          const errorMsg = "Invalid Google Client ID configuration.";
          console.error(`Invalid Google Client ID format: ${clientId}`);
          setError(errorMsg);
          setIsLoading(false);
          return;
        }

        console.log("Loading Google Identity Services...");
        await loadGoogleScript();
        
        // Wait for google object to be available with better timeout handling
        let attempts = 0;
        const maxAttempts = 100; // Increased timeout
        
        while (!window.google?.accounts?.id && attempts < maxAttempts) {
          await new Promise(resolve => setTimeout(resolve, 50));
          attempts++;
        }

        if (!window.google?.accounts?.id) {
          throw new Error("Google Identity Services not available after loading");
        }

        console.log("Initializing Google Sign-In with client ID:", clientId);

        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: (response: any) => {
            console.log("Google authentication response received");
            try {
              if (response.credential) {
                console.log("Valid credential received from Google");
                onSuccess(response.credential);
              } else {
                const errorMsg = "No credential received from Google";
                console.error(errorMsg, response);
                setError(errorMsg);
                onError?.(new Error(errorMsg));
              }
            } catch (error) {
              console.error("Error processing Google response:", error);
              setError("Error processing Google authentication");
              onError?.(error);
            }
          },
          auto_select: false,
          cancel_on_tap_outside: true,
          use_fedcm_for_prompt: false,
        });

        // Render the button if container exists
        if (buttonRef.current) {
          try {
            // Clear any existing content
            buttonRef.current.innerHTML = '';
            
            window.google.accounts.id.renderButton(buttonRef.current, {
              theme: "outline",
              size: "large",
              width: "100%",
              text: "signin_with",
              shape: "rectangular",
              logo_alignment: "left",
              click_listener: () => {
                console.log("Google Sign-In button clicked");
              }
            });
            console.log("Google Sign-In button rendered successfully");
          } catch (renderError) {
            console.error("Failed to render Google button:", renderError);
            setError("Failed to render Google Sign-In button");
            throw renderError;
          }
        }

        isInitialized.current = true;
        setIsLoading(false);
        console.log("Google Sign-In initialized successfully");
        
      } catch (error) {
        const errorMsg = `Failed to initialize Google Sign-In: ${error}`;
        console.error(errorMsg);
        setError("Unable to load Google Sign-In. Please try again later.");
        setIsLoading(false);
        onError?.(error);
      }
    };

    initializeGoogle();

    // Cleanup function
    return () => {
      if (buttonRef.current) {
        buttonRef.current.innerHTML = '';
      }
      // Optional: cancel any pending Google operations
      if (window.google?.accounts?.id?.cancel) {
        try {
          window.google.accounts.id.cancel();
        } catch (e) {
          console.warn("Error cancelling Google Sign-In:", e);
        }
      }
    };
  }, [onSuccess, onError]);

  if (error) {
    return (
      <div className="w-full text-center p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
        <p className="text-sm text-yellow-800 mb-2">Google Sign-In Unavailable</p>
        <p className="text-xs text-yellow-600 mb-3">{error}</p>
        <button 
          onClick={() => {
            setError(null);
            isInitialized.current = false;
            window.location.reload();
          }} 
          className="text-xs text-blue-600 hover:text-blue-800 underline"
        >
          Try Again
        </button>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="w-full text-center p-4">
        <div className="inline-flex items-center space-x-2">
          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
          <span className="text-sm text-gray-600">Loading Google Sign-In...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full">
      <div 
        ref={buttonRef}
        className="flex justify-center"
        style={{ minHeight: '44px' }}
      />
      
      {/* Help text */}
      <div className="text-center mt-2">
        <p className="text-xs text-gray-500">
          Secure sign-in with your Google account
        </p>
      </div>
    </div>
  );
};