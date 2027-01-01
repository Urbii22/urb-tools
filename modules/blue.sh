#!/usr/bin/env bash
# BLUE uses a local Python standard-library backend; the shell is shared with GOD.
[[ -n "${_URB_BLUE_LOADED:-}" ]] && return 0
_URB_BLUE_LOADED=1

blue_help() {
    cat <<'EOF'
urb blue — offline SOC workspace

  urb blue                          Open a fresh BLUE session
  urb blue --no-anim | --session | --check | --kill [session] [--yes]
  urb sessions attach blue [session] Reconnect to a running session
  urb blue status                   Workspace, events, alerts and cases
  urb blue workspace new|use <name> Create/select a workspace
  urb blue workspace list|status    List or inspect workspaces
  urb blue workspace sensitive on|off   Its data never leaves for the cloud
  urb blue ingest windows|linux <file> [--tz UTC|+01:00] [--year YYYY]
  urb blue ingest web <access.log> [--host NAME]   Apache or Nginx
  urb blue ingest pcap <file> [--ip IP] [--from TIME] [--to TIME] [--whole]
  urb blue sources                  Source hashes and import quality
  urb blue iocs add <file> | list | remove L-001   Your own IP/domain lists
  urb blue events [--id 4625] [--user name] [--ip IP] [--since ISO] [--limit N]
  urb blue events show E-001        Full event and provenance
  urb blue detect rules|run [--threshold N] [--window seconds]
  urb blue alerts [show A-001|status A-001 <status>]
  urb blue cases new "title" | list | show C-001
  urb blue cases link C-001 --alert A-001
  urb blue cases note C-001 "text" | evidence C-001 <file>
  urb blue cases status C-001 <status> | close C-001
  urb blue link                     RED labs this workspace may read (none by default)
  urb blue link add <lab> [--copy]  Allow reading it, or also copying evidence
  urb blue link show F-001 [--lab <lab>]       A finding, read through the link
  urb blue link copy F-001 --case C-001        Copy its evidence into a case
  urb blue link remove <lab>        Revoke it; copies you already have stay

Windows CSV: Timestamp,EventID,Host,User,IP,Message (UTF-8).
Timezone-free timestamps require --tz for use in detection; legacy syslog
also requires --year. Captures need tshark (sudo apt install tshark).
A rule match is not a confirmed incident.
EOF
}

blue_main() {
    case "${1:-}" in
        '') URB_COLOR="${color_mode:-${URB_COLOR:-auto}}" exec bash "$URB_HOME/godmode/god.sh" --profile blue ;;
        --help|-h|help) blue_help ;;
        --no-anim|--kill|--check|--session)
            local opt="$1"; shift
            [[ "$opt" == --session ]] && opt=--status
            URB_COLOR="${color_mode:-${URB_COLOR:-auto}}" exec bash "$URB_HOME/godmode/god.sh" --profile blue "$opt" "$@" ;;
        *)
            # urb blue timeline | jano | jan → la herramienta
            if declare -F names_resolve >/dev/null && names_resolve "$1" blue; then shift; "${NAME_ID}_main" "$@"; return $?; fi
            local py root
            py="$(svc_python)" || { msg_err 'python3 is required for URB BLUE'; return 127; }
            root="$(cfg BLUE_DIR '~/urb-blue')"
            URB_BLUE_ROOT="$root" URB_LABS_ROOT="$(urb_labs_dir)" "$py" -B "$URB_HOME/lib/blue_cli.py" "$@" ;;
    esac
}
