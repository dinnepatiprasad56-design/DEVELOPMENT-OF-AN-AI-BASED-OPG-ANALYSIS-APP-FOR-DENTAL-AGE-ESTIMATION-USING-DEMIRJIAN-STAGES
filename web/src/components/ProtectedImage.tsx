import React, { useEffect, useState } from "react";
import { fetchAuthorizedBlobUrl } from "../lib/api";

interface ProtectedImageProps {
  srcPath: string;
  alt: string;
  className?: string;
}

export const ProtectedImage: React.FC<ProtectedImageProps> = ({ srcPath, alt, className }) => {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    let createdUrl: string | null = null;
    setError(false);
    setBlobUrl(null);

    fetchAuthorizedBlobUrl(srcPath)
      .then((url) => {
        createdUrl = url;
        if (active) setBlobUrl(url);
      })
      .catch(() => {
        if (active) setError(true);
      });

    return () => {
      active = false;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [srcPath]);

  if (error) {
    return (
      <div className={`flex items-center justify-center bg-slate-100 text-xs text-slate-500 ${className || ""}`}>
        Image unavailable
      </div>
    );
  }

  if (!blobUrl) {
    return (
      <div className={`animate-pulse bg-slate-200 ${className || ""}`} />
    );
  }

  return <img src={blobUrl} alt={alt} className={className} />;
};
