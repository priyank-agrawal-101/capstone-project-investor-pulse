import { defineRailway, github, project, service, volume } from "railway/iac";
// This repository manages only its own resources in the environment. Other
// repositories export their own partial name.
// See https://docs.railway.com/infrastructure-as-code#multi-repo-projects
export const partial = "capstone-project-investor-pulse";
export default defineRailway(() => {
  const persistent = volume("capstone-project-investor-pulse-volume", {sizeMB: 5000, region: "us-west2"});
  const capstoneProjectInvestorPulse = service("capstone-project-investor-pulse", {
    source: github("priyank-agrawal-101/capstone-project-investor-pulse", { branch: "main", checkSuites: false }),
    build: { buildEnvironment: "V3", builder: "DOCKERFILE", dockerfilePath: "backend/Dockerfile" },
    volumeMounts: { "/data": persistent },
    deploy: { restartPolicyType: "ON_FAILURE", restartPolicyMaxRetries: 3 },
    start: "python -m investorpulse.serve",
    healthcheck: "/readyz",
    healthcheckTimeout: 120,
    replicas: { "us-west2": 1 },
  });

  return project("capstone-project-investor-pulse", {
    variables: { managed: false },
    resources: [persistent, capstoneProjectInvestorPulse],
  });
});
