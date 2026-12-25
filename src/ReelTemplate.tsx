import {
  AbsoluteFill,
  CalculateMetadataFunction,
  Composition,
  Easing,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Audio, Video } from "@remotion/media";
import { Caption, createTikTokStyleCaptions } from "@remotion/captions";
import { loadFont } from "@remotion/fonts";
import { z } from "zod";
import { useMemo } from "react";

loadFont({ family: "Archivo Black", url: staticFile("fonts/ArchivoBlack-Regular.ttf") });
const fontFamily = "Archivo Black";

export const reelSchema = z.object({
  hook: z.string(),
  hookAccent: z.string(),
  keyword: z.string(),
  ctaLine: z.string(),
  handle: z.string(),
  accent: z.string(),
  captions: z.array(
    z.object({
      text: z.string(),
      startMs: z.number(),
      endMs: z.number(),
      timestampMs: z.number().nullable(),
      confidence: z.number().nullable(),
      pageBreakAfter: z.boolean().optional(),
    }),
  ),
  audioSrc: z.string(),
  bgVideo: z.string().nullable(),
  bgDim: z.number().min(0).max(0.85),
  ctaStartMs: z.number(),
});

export type ReelProps = z.infer<typeof reelSchema>;

const OUTRO_SECONDS = 2.2;

const calculateMetadata: CalculateMetadataFunction<ReelProps> = ({ props }) => {
  const lastEndMs = props.captions.reduce((max, c) => Math.max(max, c.endMs), 0);
  const durationInFrames = Math.max(150, Math.round((lastEndMs / 1000 + OUTRO_SECONDS) * 30));
  return { durationInFrames };
};

const Background: React.FC<{ bgVideo: string | null; bgDim: number; accent: string }> = ({ bgVideo, bgDim, accent }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const drift = interpolate(frame, [0, durationInFrames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  if (bgVideo) {
    return (
      <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#000000" }}>
        <Video
          src={staticFile(bgVideo)}
          muted
          loop
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            scale: `${interpolate(frame, [0, durationInFrames], [1.02, 1.09], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            })}`,
          }}
        />
        <AbsoluteFill style={{ backgroundColor: `rgba(5,8,20,${bgDim})` }} />
        <AbsoluteFill style={{ background: "linear-gradient(rgba(0,0,0,0.55), transparent 32%)" }} />
        <AbsoluteFill style={{ background: "linear-gradient(transparent 52%, rgba(0,0,0,0.62))" }} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ background: "linear-gradient(160deg, #0f172a 0%, #1e1b4b 55%, #111827 100%)" }}>
      <div
        style={{
          position: "absolute",
          width: 900,
          height: 900,
          borderRadius: "50%",
          backgroundColor: accent,
          opacity: 0.16,
          filter: "blur(120px)",
          translate: `${-200 + drift * 500}px ${-250 + drift * 300}px`,
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 700,
          height: 700,
          borderRadius: "50%",
          backgroundColor: "#7c3aed",
          opacity: 0.2,
          filter: "blur(120px)",
          translate: `${500 - drift * 400}px ${1200 - drift * 350}px`,
        }}
      />
    </AbsoluteFill>
  );
};

const HookTitle: React.FC<{ hook: string; hookAccent: string; accent: string }> = ({ hook, hookAccent, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = hook.split(" ");
  const accentWords = hookAccent ? hookAccent.split(" ") : [];
  return (
    <div
      style={{
        position: "absolute",
        top: 190,
        left: 70,
        right: 70,
        textAlign: "center",
        fontFamily,
        fontSize: 78,
        lineHeight: 1.12,
        color: "#ffffff",
        textTransform: "uppercase",
        textShadow: "0 6px 0 rgba(0,0,0,0.85)",
      }}
    >
      {words.map((word, i) => {
        const enter = spring({ frame: frame - i * 3, fps, config: { damping: 200, stiffness: 260 } });
        const isAccent = accentWords.includes(word.replace(/[^a-zA-Z0-9]/g, ""));
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              marginRight: 18,
              opacity: enter,
              translate: `0px ${(1 - enter) * 40}px`,
              scale: `${0.85 + enter * 0.15}`,
              color: isAccent ? accent : "#ffffff",
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};

const CaptionsLayer: React.FC<{ captions: Caption[]; accent: string }> = ({ captions, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { pages } = useMemo(
    () => createTikTokStyleCaptions({ captions, combineTokensWithinMilliseconds: 1000 }),
    [captions],
  );
  const nowMs = (frame / fps) * 1000;
  const page = pages.find((p) => nowMs >= p.startMs && nowMs < p.startMs + p.durationMs);
  if (!page) return null;
  const pageEnter = interpolate(nowMs - page.startMs, [0, 120], [0.92, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.ease),
  });
  return (
    <div
      style={{
        position: "absolute",
        bottom: 430,
        left: 60,
        right: 60,
        textAlign: "center",
        fontFamily,
        fontSize: 92,
        lineHeight: 1.18,
        textTransform: "uppercase",
        scale: `${pageEnter}`,
      }}
    >
      {page.tokens.map((token, i) => {
        const active = nowMs >= token.fromMs && nowMs < token.toMs;
        const pop = active
          ? interpolate(nowMs - token.fromMs, [0, 110], [1.22, 1.08], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            })
          : 1;
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              whiteSpace: "pre",
              color: active ? accent : "#ffffff",
              scale: `${pop}`,
              WebkitTextStroke: "3px #000000",
              textShadow: "0 5px 0 rgba(0,0,0,0.9), 0 0 22px rgba(0,0,0,0.55)",
            }}
          >
            {token.text}
          </span>
        );
      })}
    </div>
  );
};

const ProgressBar: React.FC<{ accent: string }> = ({ accent }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return (
    <div style={{ position: "absolute", bottom: 92, left: 70, right: 70, height: 10, borderRadius: 5, backgroundColor: "rgba(255,255,255,0.22)" }}>
      <div
        style={{
          height: "100%",
          borderRadius: 5,
          backgroundColor: accent,
          width: `${(frame / durationInFrames) * 100}%`,
        }}
      />
    </div>
  );
};

const CtaCard: React.FC<{ keyword: string; ctaLine: string; accent: string }> = ({ keyword, ctaLine, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 160, stiffness: 220 } });
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 260 }}>
      <div
        style={{
          backgroundColor: "#ffffff",
          border: "6px solid #000000",
          borderRadius: 28,
          padding: "44px 54px",
          textAlign: "center",
          maxWidth: 860,
          opacity: enter,
          scale: `${0.8 + enter * 0.2}`,
          translate: `0px ${(1 - enter) * 60}px`,
          boxShadow: "0 18px 0 rgba(0,0,0,0.85)",
        }}
      >
        <div style={{ fontFamily, fontSize: 44, color: "#111827", textTransform: "uppercase" }}>Comment</div>
        <div
          style={{
            fontFamily,
            fontSize: 118,
            color: "#111827",
            backgroundColor: accent,
            borderRadius: 16,
            padding: "6px 28px",
            margin: "14px 0",
            textTransform: "uppercase",
          }}
        >
          {keyword}
        </div>
        <div style={{ fontFamily: "Arial, sans-serif", fontSize: 40, fontWeight: 700, color: "#374151" }}>{ctaLine}</div>
      </div>
    </AbsoluteFill>
  );
};

const ReelInner: React.FC<ReelProps> = (props) => {
  const { fps } = useVideoConfig();
  const ctaFrom = Math.round((props.ctaStartMs / 1000) * fps);
  return (
    <AbsoluteFill>
      <Background bgVideo={props.bgVideo} bgDim={props.bgDim} accent={props.accent} />
      <Audio src={staticFile(props.audioSrc)} />
      <HookTitle hook={props.hook} hookAccent={props.hookAccent} accent={props.accent} />
      <CaptionsLayer captions={props.captions as Caption[]} accent={props.accent} />
      <Sequence from={ctaFrom}>
        <CtaCard keyword={props.keyword} ctaLine={props.ctaLine} accent={props.accent} />
      </Sequence>
      <div
        style={{
          position: "absolute",
          top: 70,
          right: 64,
          fontFamily: "Arial, sans-serif",
          fontSize: 36,
          fontWeight: 800,
          color: "rgba(255,255,255,0.85)",
        }}
      >
        {props.handle}
      </div>
      <ProgressBar accent={props.accent} />
    </AbsoluteFill>
  );
};

export const CaptionedReel: React.FC = () => {
  return (
    <Composition
      id="CaptionedReel"
      component={ReelInner}
      durationInFrames={300}
      fps={30}
      width={1080}
      height={1920}
      schema={reelSchema}
      calculateMetadata={calculateMetadata}
      defaultProps={{
        hook: "Your reel isn't boring",
        hookAccent: "boring",
        keyword: "HOOK",
        ctaLine: "and I'll send you the template",
        handle: "@yourhandle",
        accent: "#FACC15",
        captions: [
          { text: "Your", startMs: 0, endMs: 300, timestampMs: 150, confidence: null },
          { text: " reel", startMs: 300, endMs: 650, timestampMs: 475, confidence: null },
          { text: " isn't", startMs: 650, endMs: 1000, timestampMs: 825, confidence: null },
          { text: " boring.", startMs: 1000, endMs: 1500, timestampMs: 1250, confidence: null },
        ],
        audioSrc: "reel-audio.wav",
        bgVideo: null,
        bgDim: 0.25,
        ctaStartMs: 1200,
      }}
    />
  );
};
