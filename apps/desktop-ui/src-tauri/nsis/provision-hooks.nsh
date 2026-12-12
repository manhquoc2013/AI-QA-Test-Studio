; Installer-time provisioning of the third-party MCP launchers (F-048).
;
; A builtin manifest that calls uvx/npx only works where those launchers exist.
; Shipping ~2 GB of wheels and a browser inside a 46 MB installer would force a
; full re-release on every upstream bump, so the install fetches them once,
; here, and shows one line per step in the detail log. `orchestrator.exe
; --provision` exits 0 only when all four steps finished; a failure asks the
; person whether to fetch again, and a skip leaves the app able to retry later
; from Configuration > MCP.
!macro NSIS_HOOK_POSTINSTALL
  Push $R0
  Push $R1
  Push $R2
  SetDetailsPrint both
  StrCpy $R2 "$INSTDIR\binaries\orchestrator.exe"
  IfFileExists "$R2" provision_ready 0
  StrCpy $R2 "$INSTDIR\orchestrator.exe"
  IfFileExists "$R2" provision_ready 0

  DetailPrint "Không thấy orchestrator.exe — bỏ qua tải thành phần MCP."
  Goto provision_done

  provision_ready:
  DetailPrint "Chuẩn bị thành phần MCP: uv, gói Python/Node, Chromium…"
  StrCpy $R0 0

  provision_retry:
  IntOp $R0 $R0 + 1
  DetailPrint "Lần tải thành phần MCP thứ $R0…"
  nsExec::ExecToLog '"$R2" --provision'
  Pop $R1
  StrCmp $R1 "0" provision_done

  DetailPrint "Tải thành phần MCP thất bại (mã $R1)."
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Không tải được một số thành phần MCP (uv, gói Python, Node, Chromium). Bạn có muốn thử tải lại không? Bạn vẫn có thể mở ứng dụng và tải lại sau trong Cấu hình > MCP." IDRETRY provision_retry
  DetailPrint "Bỏ qua tải thành phần MCP — có thể tải lại trong Cấu hình > MCP."

  provision_done:
  SetDetailsPrint lastused
  Pop $R2
  Pop $R1
  Pop $R0
!macroend
