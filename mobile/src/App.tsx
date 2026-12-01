import { StatusBar } from "expo-status-bar";
import { useEffect, useMemo, useState } from "react";
import {
  ActivityIndicator,
  Linking,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SITE, Run, checkLabel, docName, loadRuns, money } from "./runs";

const C = {
  bg: "#071C45",
  card: "#0E2A5C",
  line: "#1F3D73",
  text: "#EEF2FA",
  sub: "#A9B8D6",
  gold: "#D9B26F",
  red: "#F28B82",
  green: "#7FD1A6",
};

export default function App() {
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);

  useEffect(() => {
    loadRuns()
      .then(setRuns)
      .catch((e: Error) => setError(e.message));
  }, []);

  const open = useMemo(() => runs?.find((r) => r.id === openId) ?? null, [runs, openId]);

  return (
    <SafeAreaView style={s.root}>
      <StatusBar style="light" />
      <ScrollView contentContainerStyle={s.page}>
        <Text style={s.brand}>AIZOYA</Text>
        {open ? (
          <RunDetail run={open} onBack={() => setOpenId(null)} />
        ) : (
          <>
            <Text style={s.h1}>Know before the auditor does.</Text>
            <Text style={s.lead}>
              Grant Audit Ready screens a Single Audit package for mechanical errors. Muse Ember reads and
              quotes; plain code does the math. Every finding shows the page it came from.
            </Text>
            <Text style={s.section}>RECORDED RUNS</Text>
            {error && <Text style={s.error}>{error}</Text>}
            {!runs && !error && <ActivityIndicator color={C.gold} />}
            {runs?.map((r) => (
              <Pressable key={r.id} style={s.card} onPress={() => setOpenId(r.id)} accessibilityRole="button">
                <Text style={[s.tag, { color: !r.synthetic ? C.gold : r.report.findings.length ? C.red : C.green }]}>
                  {!r.synthetic ? "REAL PUBLIC REPORT" : r.report.findings.length ? "ISSUE FOUND" : "CLEAN"}
                </Text>
                <Text style={s.h3}>{r.title}</Text>
                <Text style={s.body}>{r.blurb}</Text>
              </Pressable>
            ))}
            <Pressable
              style={s.button}
              onPress={() => Linking.openURL(`${SITE}/app.html#upload`)}
              accessibilityRole="link"
            >
              <Text style={s.buttonText}>Check your own PDFs on the web</Text>
            </Pressable>
            <Text style={s.fine}>
              Readiness aid, not an audit opinion or legal advice. Upload from the phone is the next step; for now
              live checks run in the web app.
            </Text>
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

function RunDetail({ run, onBack }: { run: Run; onBack: () => void }) {
  const r = run.report;
  return (
    <View>
      <Pressable onPress={onBack} accessibilityRole="button">
        <Text style={s.back}>‹ All runs</Text>
      </Pressable>
      <Text style={s.h2}>{run.title}</Text>
      <View style={s.stats}>
        <Stat label="Cost of this report" value={money(r.cost_usd)} />
        <Stat label="Findings" value={String(r.findings.length)} />
        <Stat label="Checks passed" value={String(r.passed_checks.length)} />
        <Stat label="Dropped (no quote)" value={String(r.dropped_unverified)} />
      </View>
      {r.findings.length === 0 && <Text style={s.body}>No findings. Every check that could be verified passed.</Text>}
      {r.findings.map((f, i) => (
        <View key={i} style={s.card}>
          <Text style={[s.tag, { color: C.gold }]}>{f.severity === "likely" ? "LIKELY ISSUE" : "REVIEW"}</Text>
          <Text style={s.h3}>{f.message}</Text>
          {f.evidence.map((e, j) => (
            <View key={j} style={s.quote}>
              <Text style={s.quoteSrc}>
                {docName(e.doc)} · page {e.page}
              </Text>
              <Text style={s.quoteText}>{e.quote}</Text>
            </View>
          ))}
        </View>
      ))}
      <Text style={s.section}>CHECKS PASSED</Text>
      {[...new Set(r.passed_checks)].map((c) => (
        <Text key={c} style={s.check}>
          ✓ {checkLabel(c)}
        </Text>
      ))}
      <Text style={s.fine}>
        Recorded live run of {run.model} on{" "}
        {run.synthetic ? "a synthetic package" : "one published public report (unmodified pages)"}, {run.recorded_at}.
        Readiness aid only: not an audit opinion or legal advice.
      </Text>
    </View>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <View style={s.stat}>
      <Text style={s.statValue}>{value}</Text>
      <Text style={s.statLabel}>{label}</Text>
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.bg },
  page: { padding: 20, paddingBottom: 48 },
  brand: { color: C.text, letterSpacing: 4, fontWeight: "600", marginBottom: 20 },
  h1: { color: C.text, fontSize: 34, fontWeight: "700", lineHeight: 40 },
  h2: { color: C.text, fontSize: 24, fontWeight: "700", marginVertical: 12 },
  h3: { color: C.text, fontSize: 17, fontWeight: "600", marginTop: 4 },
  lead: { color: C.sub, fontSize: 16, lineHeight: 23, marginTop: 12 },
  section: { color: C.gold, fontSize: 13, fontWeight: "700", letterSpacing: 1.5, marginTop: 28, marginBottom: 10 },
  card: { backgroundColor: C.card, borderColor: C.line, borderWidth: 1, borderRadius: 14, padding: 16, marginBottom: 12 },
  tag: { fontSize: 11, fontWeight: "700", letterSpacing: 1 },
  body: { color: C.sub, fontSize: 14, lineHeight: 20, marginTop: 6 },
  error: { color: C.red, marginBottom: 12 },
  button: { backgroundColor: C.gold, borderRadius: 999, paddingVertical: 14, alignItems: "center", marginTop: 12 },
  buttonText: { color: C.bg, fontWeight: "700", fontSize: 15 },
  fine: { color: C.sub, fontSize: 12, lineHeight: 17, marginTop: 20 },
  back: { color: C.gold, fontSize: 15, marginBottom: 4 },
  stats: { flexDirection: "row", flexWrap: "wrap", gap: 10, marginBottom: 16 },
  stat: { backgroundColor: C.card, borderColor: C.line, borderWidth: 1, borderRadius: 12, padding: 12, width: "47%" },
  statValue: { color: C.text, fontSize: 20, fontWeight: "700" },
  statLabel: { color: C.sub, fontSize: 12, marginTop: 2 },
  quote: { borderLeftColor: C.gold, borderLeftWidth: 3, paddingLeft: 10, marginTop: 10 },
  quoteSrc: { color: C.gold, fontSize: 11 },
  quoteText: { color: C.text, fontFamily: "Courier", fontSize: 13, marginTop: 2 },
  check: { color: C.green, fontSize: 14, marginBottom: 6 },
});
