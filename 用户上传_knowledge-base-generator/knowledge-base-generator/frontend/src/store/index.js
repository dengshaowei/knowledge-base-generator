import { create } from 'zustand';

// Upload store
export const useUploadStore = create((set, get) => ({
  // Session info
  sessionId: null,
  filename: null,
  fileSize: 0,
  totalChunks: 0,
  uploadedChunks: 0,
  
  // Upload state
  isUploading: false,
  isProcessing: false,
  taskId: null,
  
  // Progress
  progress: 0,
  currentStep: '',
  
  // Error
  error: null,
  
  // Actions
  setSession: (sessionId, filename, fileSize, totalChunks) => set({
    sessionId,
    filename,
    fileSize,
    totalChunks,
    uploadedChunks: 0,
    error: null,
  }),
  
  updateProgress: (uploadedChunks) => set({
    uploadedChunks,
    progress: get().totalChunks > 0 
      ? Math.round((uploadedChunks / get().totalChunks) * 100) 
      : 0,
  }),
  
  setUploading: (isUploading) => set({ isUploading }),
  setProcessing: (isProcessing) => set({ isProcessing }),
  setTaskId: (taskId) => set({ taskId }),
  
  setCurrentStep: (currentStep) => set({ currentStep }),
  
  setError: (error) => set({ error }),
  
  reset: () => set({
    sessionId: null,
    filename: null,
    fileSize: 0,
    totalChunks: 0,
    uploadedChunks: 0,
    isUploading: false,
    isProcessing: false,
    taskId: null,
    progress: 0,
    currentStep: '',
    error: null,
  }),
}));

// Library store
export const useLibraryStore = create((set) => ({
  knowledgeBases: [],
  currentKB: null,
  documents: [],
  categories: [],
  searchResults: [],
  
  setKnowledgeBases: (knowledgeBases) => set({ knowledgeBases }),
  setCurrentKB: (currentKB) => set({ currentKB }),
  setDocuments: (documents) => set({ documents }),
  setCategories: (categories) => set({ categories }),
  setSearchResults: (searchResults) => set({ searchResults }),
  
  reset: () => set({
    knowledgeBases: [],
    currentKB: null,
    documents: [],
    categories: [],
    searchResults: [],
  }),
}));

// Tasks store
export const useTasksStore = create((set) => ({
  tasks: [],
  currentTask: null,
  
  setTasks: (tasks) => set({ tasks }),
  setCurrentTask: (currentTask) => set({ currentTask }),
}));
