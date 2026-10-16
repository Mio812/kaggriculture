$log = "D:\kaggle\data\index\_task_run_$(Get-Date -Format yyyy-MM-dd).log"
"start $(Get-Date -Format s)" | Out-File -FilePath $log -Append -Encoding utf8
& wsl.exe -e bash -lc "cd /mnt/d/kaggle/kaggriculture && bash tools/daily_chain_0921.sh" 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
"end $(Get-Date -Format s) rc=$LASTEXITCODE" | Out-File -FilePath $log -Append -Encoding utf8
