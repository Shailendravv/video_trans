/* Data shapes for the PehlaDynamic composition. The Python planner (planner.py) writes
   the same shapes; its TEMPLATES spec is the source of truth for field limits. */

export type TemplateName =
  | 'hook' | 'pain_list' | 'chat' | 'stat' | 'before_after'
  | 'solution' | 'phone_screen' | 'feature_grid' | 'steps' | 'cta';

export type ScenePlan = {
  id: string;
  template: TemplateName;
  badge: string;
  seconds: number;      // measured voice length + pad (or an estimate when there is no audio)
  hasAudio?: boolean;
  tts?: string;         // spoken line (not drawn; kept for reference)
  props: Record<string, unknown>;
};

export type DynamicProps = {
  audioBase: string;    // folder under video/public that holds <scene id>.mp3
  scenes: ScenePlan[];
};

export type Emojied = {emoji: string; title: string; sub?: string};

export type HookProps = {emoji: string; line1: string; line2: string};
export type PainListProps = {kicker?: string; headline: string; title?: string; rows: {label: string; value?: string}[]; emoji?: string; footer?: string};
export type ChatProps = {kicker?: string; headline: string; messages: {from: 'them' | 'me'; name?: string; text: string; time?: string}[]};
export type StatProps = {kicker?: string; headline: string; value: number; prefix?: string; suffix?: string; label: string; caption?: string};
export type BeforeAfterProps = {headline: string; beforeLabel?: string; afterLabel?: string; before: string[]; after: string[]};
export type SolutionProps = {headline: string; pillars: Emojied[]};
export type PhoneScreenProps = {kicker?: string; headline: string; appTitle: string; appSub?: string; rows: {emoji: string; title: string; sub?: string; badge?: string}[]; chips?: {emoji: string; text: string}[]; toast?: {title: string; sub?: string}};
export type FeatureGridProps = {kicker?: string; headline: string; cards: Emojied[]};
export type StepsProps = {kicker?: string; headline: string; steps: {emoji: string; title: string}[]; footer?: string};
export type CtaProps = {line: string; keyword: string; handle: string; services?: string; slogan?: string};
