{{- define "hp.labels" -}}
app.kubernetes.io/part-of: hotel-platform
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end }}

{{- define "hp.selector" -}}
app.kubernetes.io/name: {{ . }}
{{- end }}

{{- define "hp.podSecurity" -}}
runAsNonRoot: true
seccompProfile:
  type: RuntimeDefault
{{- end }}

{{- define "hp.containerSecurity" -}}
allowPrivilegeEscalation: false
readOnlyRootFilesystem: true
capabilities:
  drop: ["ALL"]
{{- end }}

{{- define "hp.isGcp" -}}
{{- if eq .Values.global.platform "gcp" }}true{{ end -}}
{{- end }}

{{/* IAM database user name = service account email without ".gserviceaccount.com" */}}
{{- define "hp.iamDbUser" -}}
{{- trimSuffix ".gserviceaccount.com" . -}}
{{- end }}

{{/* Env shared by everything that talks to Postgres and Pub/Sub */}}
{{- define "hp.backendEnv" -}}
{{- $ctx := index . 0 -}}
{{- $sa := index . 1 -}}
- name: PUBSUB_PROJECT
  value: {{ $ctx.Values.pubsub.project | quote }}
{{- if include "hp.isGcp" $ctx }}
- name: DATABASE_URL
  value: "postgresql://{{ include "hp.iamDbUser" $sa }}@127.0.0.1:5432/{{ $ctx.Values.database.name }}?sslmode=disable"
{{- else }}
- name: PUBSUB_EMULATOR_HOST
  value: pubsub-emulator:8085
- name: POSTGRES_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ $ctx.Values.secrets.name }}
      key: POSTGRES_PASSWORD
- name: DATABASE_URL
  value: "postgresql://hotel:$(POSTGRES_PASSWORD)@postgres:5432/{{ $ctx.Values.database.name }}"
{{- end }}
{{- end }}

{{/* Cloud SQL Auth Proxy as a native sidecar (initContainer with restartPolicy: Always) */}}
{{- define "hp.cloudSqlProxy" -}}
- name: cloud-sql-proxy
  image: {{ .Values.cloudSqlProxy.image }}
  restartPolicy: Always
  args:
    - --auto-iam-authn
    - --private-ip
    - --structured-logs
    - --port=5432
    - --health-check
    - --http-address=0.0.0.0
    - {{ .Values.gcp.cloudSqlConnectionName }}
  startupProbe:
    httpGet: { path: /startup, port: 9090 }
    periodSeconds: 2
    failureThreshold: 30
  securityContext:
    {{- include "hp.containerSecurity" . | nindent 4 }}
    runAsUser: 65532
  resources:
    {{- toYaml .Values.cloudSqlProxy.resources | nindent 4 }}
{{- end }}
