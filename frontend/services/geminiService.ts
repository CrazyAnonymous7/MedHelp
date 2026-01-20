import { GoogleGenAI } from "@google/genai";

// NOTE: In a real production app with a Django backend, 
// the frontend would NOT call Gemini directly to protect the API Key.
// This service demonstrates the correct Gemini API usage 
// but would typically reside on the server or use a proxy.
// For this demo, we assume the user might provide a key or we mock it.

const getClient = (apiKey: string) => new GoogleGenAI({ apiKey });

export const analyzeMedicalImage = async (apiKey: string, imageBase64: string): Promise<string> => {
  if (!apiKey) throw new Error("API Key required");

  const ai = getClient(apiKey);
  const prompt = `
    You are an expert radiologist assistant. Analyze this chest X-ray.
    Provide a professional medical report structure including:
    1. Technical Quality
    2. Key Findings (Lungs, Heart, Bones, etc.)
    3. Impression/Conclusion
    
    Format the output as clean Markdown. 
    IMPORTANT: End with a clear disclaimer that this is AI-generated and not a diagnosis.
  `;

  try {
    const response = await ai.models.generateContent({
      model: 'gemini-2.5-flash-image',
      contents: {
        parts: [
          { inlineData: { mimeType: 'image/png', data: imageBase64 } },
          { text: prompt }
        ]
      }
    });
    return response.text || "Analysis failed to generate text.";
  } catch (error) {
    console.error("Gemini Analysis Error:", error);
    throw error;
  }
};

export const chatWithContext = async (
  apiKey: string, 
  history: {role: string, text: string}[], 
  newMessage: string
): Promise<string> => {
  if (!apiKey) throw new Error("API Key required");

  const ai = getClient(apiKey);
  
  // Convert simple history to Gemini Chat format
  // Note: For complex history with images, we'd need to cache the image token or resend.
  // For this lightweight demo, we'll just do a text chat about the context.
  
  const chat = ai.chats.create({
    model: 'gemini-3-flash-preview',
    config: {
      systemInstruction: "You are a helpful medical assistant answering questions about an X-ray report. Be concise, empathetic, and always clarify you are an AI.",
    },
  });

  // We would normally hydrate chat history here
  // For now, we just send the new message
  try {
    const result = await chat.sendMessage({ message: newMessage });
    return result.text || "I'm sorry, I couldn't process that.";
  } catch (error) {
    console.error("Gemini Chat Error:", error);
    throw error;
  }
};