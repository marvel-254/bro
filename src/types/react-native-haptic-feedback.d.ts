declare module "react-native-haptic-feedback" {
  type HapticFeedbackOptions = { enableVibration?: boolean };

  const HapticFeedback: {
    trigger: (pattern: string, options?: HapticFeedbackOptions) => void;
  };

  export default HapticFeedback;
}
