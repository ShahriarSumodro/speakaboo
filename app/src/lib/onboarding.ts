let skipped = false;
/** "Skip for now" on the goal screen is remembered until the app is reopened. */
export const skipOnboarding = () => {
  skipped = true;
};
export const onboardingSkipped = () => skipped;
