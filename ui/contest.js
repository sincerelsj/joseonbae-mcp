// The offline package never fetches links or forwards their query strings.
const pages=new Set([
  "https://arena.aifactory.space/bemyagent",
  "https://arena.aifactory.space/bemyagent/notices/3d44354e-eefd-4395-933c-c01df4774673",
  "https://aifactory.space/ko/competitions/9323",
]);
export function noticeFor(text){
  const raw=(text||"").trim();
  if(!/^https:\/\/[^\s\\]+$/i.test(raw))return "";
  try {
    const url=new URL(raw);
    if(url.username||url.password||!pages.has(url.origin+url.pathname.replace(/\/+$/,"")))return "";
    return ["2026 비 마이 에이전트 · 2026.12.07 확인한 저장본",
      "작품 마감 2026.12.11 15:00 한국 시간 · 시연 영상 링크 5분 이내",
      "실제 사용 과정과 결과를 담아요. 공모전 전체 제출물에는 기획서 PDF와 운영 Endpoint도 있어요.",
      "https://arena.aifactory.space/bemyagent"].join("\n");
  } catch {return "";}
}
