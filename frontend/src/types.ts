// Mirrors the backend FrameResult schema (app/schemas.py).

export interface Point2D {
  x: number;
  y: number;
}

export interface Landmark {
  x: number;
  y: number;
  z: number;
  visibility?: number | null;
}

export interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface FaceDetectionResult {
  detected: boolean;
  boxes: BoundingBox[];
  count: number;
}

export interface GazeResult {
  left_iris: Point2D | null;
  right_iris: Point2D | null;
  gaze_x: number;
  gaze_y: number;
  movement_rate: number;
  state: string;
  blink: boolean;
  ear: number;
  behavior: string;
}

export interface DrowsinessResult {
  drowsy: boolean;
  level: string;
  score: number;
  perclos: number;
  blink_rate: number;
  eye_closure_ms: number;
  microsleep: boolean;
  yawning: boolean;
}

export interface RecognitionResult {
  recognized: boolean;
  name: string | null;
  similarity: number;
}

export interface PoseResult {
  landmarks: Landmark[];
  detected: boolean;
  posture: string;
  motion_energy: number;
}

export interface GestureResult {
  left_hand: Landmark[];
  right_hand: Landmark[];
  hands_count: number;
  gesticulation_rate: number;
  activity: string;
}

export interface EmotionScore {
  label: string;
  score: number;
}

export interface EmotionResult {
  dominant: string;
  scores: EmotionScore[];
  source: string;
  expressions: EmotionScore[];
}

export interface AttentionResult {
  screen_point: Point2D | null;
  on_screen: boolean;
  attention_score: number;
  dispersion_score: number;
  head_yaw: number;
  head_pitch: number;
  head_roll: number;
}

export interface FrameResult {
  timestamp_ms: number;
  frame_index: number;
  fps: number;
  process_ms: number;
  face: FaceDetectionResult;
  face_landmarks: Landmark[];
  gaze: GazeResult;
  drowsiness: DrowsinessResult;
  recognition: RecognitionResult;
  pose: PoseResult;
  gesture: GestureResult;
  emotion: EmotionResult;
  attention: AttentionResult;
}

export interface FeatureInfo {
  id: string;
  label: string;
  description: string;
  depends_on: string[];
  output_field: string;
}

export interface ReadyMessage {
  type: "ready";
  features: string[];
  jpeg_quality?: number;
  max_width?: number;
  max_height?: number;
  target_fps?: number;
}
