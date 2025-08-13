import React, { useState } from 'react';

interface VoiceAssistantProps {
  onVoiceResult: (result: { query: string; response: string; audioUrl?: string }) => void;
}

const VoiceAssistant: React.FC<VoiceAssistantProps> = ({ onVoiceResult }) => {
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  let mediaRecorder: MediaRecorder | null = null;
  let audioChunks: Blob[] = [];

  const startRecording = async () => {
    setError(null);
    setRecording(true);
    audioChunks = [];
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorder = new MediaRecorder(stream);
      mediaRecorder.ondataavailable = (e) => {
        audioChunks.push(e.data);
      };
      mediaRecorder.onstop = async () => {
        setIsLoading(true);
        const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
        const formData = new FormData();
        formData.append('audio', audioBlob, 'voice.wav');
        try {
          const res = await fetch('/api/ai-features/process_voice_query', {
            method: 'POST',
            body: formData,
          });
          if (!res.ok) throw new Error('Voice query failed');
          const data = await res.json();
          onVoiceResult(data);
        } catch (err) {
          setError('Voice query failed');
        } finally {
          setIsLoading(false);
        }
      };
      mediaRecorder.start();
      setTimeout(() => {
        if (mediaRecorder && mediaRecorder.state === 'recording') {
          mediaRecorder.stop();
        }
      }, 5000); // 5 seconds max
    } catch (err) {
      setError('Microphone access denied');
      setRecording(false);
    }
  };

  return (
    <div className="flex flex-col items-center">
      <button
        className={`rounded-full p-4 bg-blue-500 text-white shadow-lg hover:bg-blue-600 focus:outline-none ${recording ? 'animate-pulse' : ''}`}
        onClick={startRecording}
        disabled={recording || isLoading}
        title="Ask a question by voice"
      >
        {recording ? 'Listening...' : '🎤 Voice Assistant'}
      </button>
      {isLoading && <div className="mt-2 text-blue-500">Processing...</div>}
      {error && <div className="mt-2 text-red-500">{error}</div>}
    </div>
  );
};

export default VoiceAssistant;
