Reading kernel: tetsutani/market-smart-farming-kaggriculture
Cells: 27 (11 code, 16 markdown) | 233442 chars


--------------------------------------------------------------------------------


--------------------------------------------------------------------------------

Read the notebook in four passes                                                


--------------------------------------------------------------------------------

1. One policy, one narrow timing change                                         


--------------------------------------------------------------------------------

2. Conservative reservation rules                                               


--------------------------------------------------------------------------------

                                                                                
 import pandas as pd                                                            
                                                                                
 route_rules = pd.DataFrame([                                                   
     ("Parent action", "all turns", "frozen controller", "produce the normal    
 farmer, worker, and market action"),                                           
     ("Sale reservation", "288–695", "up to 4 future own actions", "advance     
 only quantities already scheduled to sell"),                                   
     ("Block boundary", "every 72 turns", "hard stop", "never reserve across    
 the next shop transition"),                                                    
     ("Terminal planner", "712–718", "physical closeout", "protect delivered    
 stock and final liquidation"),                                                 
 ], columns=["phase", "step", "decision", "purpose"])                           
                                                                                
 safety_rules = pd.DataFrame([                                                  
     ("Available stock", "required", "never reserve unsupported quantity"),     
     ("Pickup / same-item buy", "barrier", "stop before future stock            
 consumption"),                                                                 
     ("Debt ledger", "exact quantity", "remove the reserved amount from its     
 future sale"),                                                                 
     ("Market-order cap", 10, "keep the environment order surface bounded"),    
     ("Ambiguous animal return", "abstain", "preserve the parent action"),      
     ("Fallback", "parent action", "exceptions do not rewrite the base          
 policy"),                                                                      
 ], columns=["control", "value", "role"])                                       
 route_rules                                                                    
                                                                                

--------------------------------------------------------------------------------

                                                                                
 from IPython.display import HTML, display                                      
                                                                                
 def _kg_table(frame, title):                                                   
     html = frame.to_html(index=False,                                          
 escape=True).replace('class="dataframe"','class="kgvt"')                       
     display(HTML(                                                              
         '<div style="background:#fff!important;border:1px solid                
 #d5e3da;border-radius:17px;padding:14px                                        
 16px;overflow-x:auto;color:#173322!important;color-scheme:light">'             
         f'<div                                                                 
 style="font-size:11px;letter-spacing:.12em;text-transform:uppercase;font-weigh 
 t:800;color:#176b42;margin-bottom:9px">{title}</div>'                          
         '<style>.kgvt{border-collapse:collapse;width:100%;font-size:12.8px;bac 
 kground:#fff!important;color:#203a2c!important}.kgvt thead,.kgvt               
 th{background:#edf5f0!important;color:#173322!important}.kgvt th,.kgvt         
 td{padding:9px 10px;border-bottom:1px solid #e2ebe5!important}.kgvt            
 tbody,.kgvt tr,.kgvt                                                           
 td{background:#fff!important;color:#203a2c!important}.kgvt tbody               
 tr:nth-child(even) td{background:#f7faf8!important}</style>'                   
         + html + '</div>'                                                      
     ))                                                                         
                                                                                
 _kg_table(route_rules, "Public routing and closure checkpoints")               
 _kg_table(safety_rules, "Bounded market and execution guards")                 
                                                                                

--------------------------------------------------------------------------------

3. Four layers, each with a narrow job                                          


--------------------------------------------------------------------------------

4. Freeze the exact single-file submission                                      


--------------------------------------------------------------------------------

                                                                                
 import base64, hashlib, io, tarfile, py_compile                                
 from pathlib import Path                                                       
                                                                                
 VARIANT = "restored_results54_horizon4"                                        
 EXPECTED_ARCHIVE_SHA256 =                                                      
 "572a76118531df5e58f98739f440a9af7e86e1ec34f715c0e1ce95df7fe198cf"             
 EXPECTED_MAIN_SHA256 =                                                         
 "94c1c2c05ae7cde8fca9ee3957b01112c1cbab82c7434aae6a5f24fa7485bc4c"             
 EXPECTED_MEMBERS = ["main.py"]                                                 
 ARCHIVE_B64 =                                                                  
 """H4sICMwZpWoC/3N1Ym1pc3Npb24udGFyAOy9Z3vqTLIouj/7VwgHNsF4kcMiY3I2wRivuwCBBIg 
 ggSSSAf/200GRYPud2XOee869fmbeBaK7urq6unK3nn49/YpVyW2WJima/6//yJ8d/1371253udXP8 
 LnD7nQ4/4vY/tf/hr+VIJI8GP6//r/55/QTc5GZ02GHzx9w2t0BV+Ap4Ah47E7PzX/9/3//1//NSYZ 
 9Wuz+o2PATe11uy/uf4fd4/Z63P/l8Dg9DqfD7XOAdg6Hw+X6L8L+v3P/8xwnftXuu9//D/27I1JvV 
 ZvD5yIYgZuRIk1wC5pl2BExJ/kpLRICvVzR7IAmGFZYMDxNEf0dsRuTO7/jlzDmFjaeW4k0b7MHHA6 
 bwMwXM5owxRfkYEzbnE9289PNHVEgRyOeGaxm4oqn8YBeHzEgWYqhwJBPRJkDA636c0YUwQDkSuTmp 
 MgMyNlsB/vHRZFn+iuR4djfhDgGPwqiMBgz7JSePUrIPBIULYh9nha4RwCBJ7e+R0KkRWElkizzCKA 
 s+LXA7EiWAOMSSTAWzzBEZrb6oLj1E6GiDADxzJqEowlBguUAIrRA8LQItgqcPj3jNuezWrscxC88N 
 w8YOT6eg7YJmidFovJB849EnV6I9LxP80SAcNqdXgiiTs/oAZzynB6MAZrC/Dcx4LlFd7Hqz5hBl+M 
 BLoA89AaQn6LBylA0KxIDjh0y/ByhCNYN4LZcwaWBIKuoJ/HqdDoSv8B/3c9g4hy1GsDGv4Coh2s7A 
 zMhR/RvhSaPmvlDKBWeGTEsOSNoMBY3ZwYCohrDivSIR+MGVYqsFoLI0+QcgB3QrACINeRml4kE1I1 
 MJPdPifQMKDOihd/SqhIUubMBQhCCyPFgEsRoRfJU8HRFicV4J0AWAkzAz9FcAG8MVjSASFLkAlJd5 
 ABGYLE2jDgmvG6w8LgtI4A1JwAzr2aYDZ5OyAMXhEQUJURyQWPioMUCUNGuWJAMD7bQ4vflvWIPnFL 
 8lFCeR0wnd+A3UQd9QR+/ZiUfCYEEO20GzLZHdYYDkh9x0jwh0NqKhcqdAMwlCAwgoTpm8PpGUnYNA 
 gFQhiwDZ4i5Up452Lrkten5H4khz33QrGZFwTN5ScH/vv3DqBJFzFNf93ileQGiBOb1SORJFnDEDgx 
 md3/RbSyKi9+/fm02mycSDfXE8aNfMgv/UrBspGqlOhEvJ4nnSjmZa+Qq5TqRrtSIZj31SNRS1Vol2 
 XyGjx9Rq2Su3qjlEk34RAHieCKS9BBwFmYnLQlupRneAsYBAg+IAiCiRDBzuKqYs8AepHBPsLN4YiX 
 Qj2CRNcygAIOtKcC+srgkSAFw9RALrh1YjAEG4wAjgNUajcE+44bgC5AiFDdYzYF4uYQdx5+hN+AWO 
 yAlxiLBbViwvAAx0JkRd1B+jzme+UBjKpAu9RHHYOeDoYFMYRGXieqKn6BBjwB/p9AAZ6isWDhVNA8 
 acSeAJOMCCALaKoA40ERClAH7FiEAyCvyHNgAJE/LX2YI+Uc4K/h0BQQvD36bzzlWgSU1xeIDQcKDP 
 hFpjke4LFb8goMCUaGxwgTqmt1KcG7RhATCxJhxZ24DRSIFJPtAhIgAFYA+P0LBNSABG8B2Chz8I6I 
 EFD0skI1wOeHYwmowlpAD0m5MIyIAfkAjkwi6nkIbBvIYgGNiADZosYQxs4CwhswQ0HVB8wMI3OSxP 
 5jRgBwgE14CFdRKBNYVwBqsB1gyIJdkmABon2YBMQYMWFYdfA2uehZoc6tbwgT6w0/8rVnLBeB/kDp 
 rhlpBeDyh5RcFBL0FWDMCRGcBRaYgoM2AuA9vELRIFxmwDsYcgE0KNuD8lP8WPD2keSj70a9DRP8pM 
 qI4igGTxFpEXXKGHcxWiCxgm0ITA6hOoL6wShK4obiBTCegIcEiUWAt5N2JQCmAcJNHWUoMmdEKq2e 
 wTDP6RNBU+hPAIOdTINkdfgYWCOgfiBYQ3nPZKAE6VN3EgFQCbEvKjIaezKSvQ4IkMKEQwEf9RBUoJ 
 xMG22rBwA3HIQSlCY8Af4C5gMe6qetlHZjzGst+AULCuxsYFQxJiLvFKQFaHD89Ex4b8BBhjqQW5EJ 
 1izCsPB3NBsFklCY4JykgctYkMyP7M1lOaKTYI5TAkDUHpMRipEZ+yNIQG5mKOMRUo6G9hQSQKEL9h 
 GglY6wAMYFp0FsS2d2gK1AKYBPgrrBtfAGNRmaLzVaznh5JydBd0wQkjXB7yhVwpMvUkKigwMLUkCf 
 QJwW4nCzarsichnsD8BSWbHAwtHxwp2zGzGCsExtg+YBpxyCLbc2gxYUcDogk7SOCBtTmePkbACItv 
 Ha3KeCgpqQFwD9oLUgwIDdDWwZ0lKzccx44l+GqVBvqxMQjcUpGiYqQy6WVRANI2oanoc+t7mB6QfK 
 IdyB90GTmwIyc7aCRPkUE7AP+gZzDknPaLDMBNMX5ITlAyuVRp2UV8p4hBqlEc0M9FzxDJSDZCxc54 
 HR3KJtaN6pCTGlDyvpYwQaC060Q4m1KsmxUWBymE+oHWlybxKNmu4hQX3As9BdVwir+JIAoWzGI4xD 
 +CEVpk6ChkPQ/M1HUVUcK80s9ozV8oBxHCMBd0KcBUYeAIF8ZQz+zGohbZV63CjRsNyhiHHRDfiXPA 
 eH9CNejT84QZ2142JNFhsyKldaBgHtDT35aJRiklyiomwithPD4pQrTSDjtOOB/Kl5AcjIz7IsCH+R 
 Rq+wUw0rYCcB3EPQiH2jtFQ3VzgBpWKkNZgaoNbHlo1hvWvI/6sSMjic0dIf0Azb0YCUIsuPDzJFcl 
 QzUFpKKWoVGb2Vi6GcscyiYkLAAzh23EsDGRpEVShFb0NZSjThaYEYs0hWAOeF6IRJf5E0ozm5h6IQ 
 ktHv46fby9j6x4ZXpy3vzBwaUlphQjs5PhiaAnwlaAA4DpiiNpD5AXTuSdnvi0JI4g0MPOEB7rO6hO 
 a3ZmKqwcj4RGWiqwcGfFVLI1hpRX2HFLHHwRfdJtwW1MpwGGpbQkIqAQgbgjmxDZFsAoxPMFtiNC1o 
 ENFKZEojIGbVhoM3CcqwN8YIA5g6/2oAFxY+gu8btyJm4sw15GnxjgLG45gZQ7F+wBiQfFA4qe3mgD 
 9h/C8jfZ/JQK/6xhw4oChh4MSPBFlCeAMyxkhbQE8k40fqLendCkdvIID8b9YIxgKSPulwuzXJVSSi 
 i/69ZKxPoSC9EuAGBgyPK5hZAUsAumJlY4Blr1hK4BADcmFzTyGpUkUL+PDccQssRqA16BoQ1/i+QO 
 xwv4mVSZIVkhEt2JhJG6vwgKfCKySOTi8UMurocC5gA0RvKOAm9wYxkAOVxW90UAT0RGC2dFRnLgt0 
 tCCTPoL075IGMkv0nmlF1plY0mAQzcMQ5lpY0KRCUwK5R/AbU8bSDOi3sYUuaGkwCG416BKVBNnBRZ 
 B35ROSGkBs0npcAJBrkdWWBRGaE0SBHJPwZCUMpfGBS1ZzGbuc5QbAh0sHJDLgVtMXwd8AHJDEjN8K 
 KEeGEZ/QIqw1AOXkCWpviRH5+JQiRFsHIC5Kzr4U0UBdqJ09OXps5sn4BIGzU6XlTNb1kR1jaQbIzo 
 +49SVXK1hnWJlL0UVR5hxRk4w+G92V2VOgM4EHvlFJFhfuJqNHauNUTQmBO7lQJeCqrgLxkZBvpRGp 
 9YTWiBYKGKBhuNZdCv9AyAv9yGo2ud9yl4PdlifeoOl2INFp2m9M0XnccEccWgizhfmv1tIk04zmvA 
 AeOIN4QTezXgKVmwGShcNMa1RqfFP6dTZlEOuXUXwlKalgdua8ZGYeVVFMd+m0wkoBDTjxkLeCmMCz 
 kHyk1okMCikOF4SHUAYreU5gIENL5+APN+Dip8Chb5ppgAvJCAF6n09QNrwyrMsoj3IWqdn2UuP8Ri 
 lGKhrbYo84wQQysJpyUBBAKiVzA6VwI6y1CLG9lKAhBikMGM9BPcLKQtHhX8qJW6cl+wumEzwlImaG 
 YU/hCcjohA9yWK43cc+oWbNKtiOgPN6c0EjTsdaNpd6BGXFzYS2dURqunAya7viRYU5JCHq7KjvRFE 
 kMRhlJKOkCSGERSBE8HTeTxJzTWAbpM74s0RgwIoMxoUoAunD7/IHVS9zQwtQYwQyWhSsp4qlRXKXX 
 CacKXeAS1SkDHePq9rw+REcxQlUlQ6Y5UDXo+Asc/XqI3KduQmkic5IdcoNbwbA8hUwT4nnjhAEies 
 sGp7pR1YmEcEbjs0EShSeAAN8bY94OS7hLBNauPzBDszCvhSOCvqK4ztHZOUZL2HZJsO12uQVE3JEX 
 Bzzz0sLQ8qoMjT0Ci1E/2xyNeBwEsiX5myIuDwRaKollqNZdNYh0HyaIHe57y0p5LPkRqOaQCyHFxk 
 6FIGvDSsD3Br845EhPoq3zMRXKpHgwyilHyAZsSJ6E53cJAMNKMtKjDwCEDbWKdFX3BT9CGIC+kxjA 
 gTUaMG17A6FG7oYbIVd1dcXy0MURlkyGIcHBd1FFF4iwvp9PjimUPI+HIWIecdRIsUvyiE4/jbHk8y 
 L2SshvYV1YtTOGJaLJACwtoCektGG7AQBccQdUkfzQxl92pjaoJt2nCbFdDa1qfAo56GmLCZmRfGz3 
 /Zw6hZLwhVDUshIFg05hSM6/4r8yJsJuSn0I6qc9hVxBu6xFyK6HiQegJK6A+BJqicbILbhDdAkmDY 
 RsFB3UBPRUnbAR8SbQhdtLOQX4gvaUHOpWAxLRCGJ4ekTzOnp16OprMhhcITtmUEaAQ1djrFIfkrIh 
 Ne03WCy6ClEDEhpCanCHnML6nWEcwNkfza5ifkL4CzCTexo1lZpbxftTGxSQ3WS5RQVwCDAIBrBA0C 
 dASA9OBm8OUPcQIUBzYLgMwUWlZNE4OjDCfxZXlnSavoqRBLigNlWa+JyLJCMhlg6nrIdECti2g0E7 
 ZHgrC/R12oVEEALp2WlGB1hU5TGq07lFdQEk+CCrCJogxDGCcO8na9jDkqltuM4y9ATVxG68Tufotk 
 YjXc3WV0K1cI1tpNohWvFaLlxu5VJ2o1LQFC5U0ES+3iUKunASGE4Oz4FsY0xW082GQ/KE04V11d6H 
 4LinLsx1wtBHJkBPGXxLIgKyNXKOYegRrULblyularpxJlVLlxiNRStWeswDTeCJXzDXaiKnSuUY5V 
 cfFFXEFSjVeAwvYLMZrRLVZq1bqKaytcYZ0BjMlYBYLMDCDsigo4yTV8ZwwEFhHnlvwDHQA0MSHgON 
 gI8STqnzWxHlxdFQQgHUFJ62Kd0ZAukDgBozirGM1IGWZURxZm2Y+d6dVfvQ/gWcyeWHHIkP2mRkqJ 
 shB3U0AU4oVETYYDng0QyFagCnw+HUhIDlbB1hK1IYwWHo0Y0awms/8qOT+H3WBaE1U6tt9YMLmBsx 
 PzJg+MhERgiMYH9FkYuRhRVibIaBqgcv7BktancKBwSJ1AWcMGlyKT6ClJufkSJ+PgP3lQgm1ZEJY0 
 LDWQJeDZ2A1nZQagcYQjkfDxKMEVpbnMDIIcIchdx7XD0ArQKPrYd781NFGdF0pcmiFnzCstLAaCay 
 PXpi+rA6QMYOTn3GYiUccR22YmT7OOYUFcosFCSOa0K6ApVnEkGRmsL4MVSjMhitWNZKQ8rxYLQNzG 
 pCltXTBg9MCYCTImdABOA0XKlCUpABJrRmUGB5KBS5gZ0jEkAs/pAHUnRF4IuIDqEUgPWQpDcePq4p 
 es1laY+gc6DfzeXL0y7SibNsOxhyHI7coNntSeIBixcASHNJI5gCRiLAkYaksmswCh24lKblDvEjPW 
 ViCow3bYRLP5BkQXH8mxcmQ/fMLiiZoU+MkEpgV3EeSN8cIJ8ks4MhkuQ30urADqxAO0VYDWp0lqv5 
 hZ7ocj2LRS8keFH6WHkORqwpchDOymNTckFb+qzEsDWNI8WzooTFDLMuhOMDSANFoqKERRQ+BY4T7A 
 KubuhD+J/k5klWy4a5QU7vZVzyvZgWluDeQ3zSPSo5x6PfxPObd30nminZaO0gJlbqKs7DR8KfGEFX 
 wUdk6VU5CnXypuFBpE69WQbPc22+4qChqAeTvTirr0BZHwt8QShtdvgwWL/6w06NUZKKPa6iGOwd2F 
 b9A9eHYj3xUIwpDhp5RAgHUChAJWFH0YXaWBjx7++fvrdYlgnESSVfuZCZDUljyNzXe/BNhSnLsfys 
 1FLpdLA9gMBMoaoDcZAGYKTNYoK3iInkhGsWvy03DvSTsgA7YKklgFFzASABpArrOBJiGw62lCK8q+ 
 VFrzE+A/6A1jF09ZMAuZGUuJ5b7tFrag7LDKjYC7HoLUEQBeCi1b6GO0Wd9pTIhiCpgSUZTnSDRUM4 
 7K0EjNehC8oMxzNyr7KGmUP/swN9f4g/CH+B7kmf+q3SRWIfSeGp6pnrUluISJthAqW81BzEQ2QOCQ 
 gMrQCkhILsLDCs5wkiYKnymMZo0EQiuj2J6pC64KLM4KeqKjb8p+S0CP6FcT8HqaKXbT7yBa9aMVMe 
 HAWkCgOdVYjAlom1w3db/Nw192cCXiFinaR0a8iZAxhLgJjBBdrRCRfbAM+bZ08pJJY6j+gbC+eyeb 
 m5vb/X17ahS3IYEwk6uTidMC/hTdQfcDVjfLlLAqkRqwvx0cxMnLKiTBdKKhNlwm2TVUKgGHy69zxF 
 AdfQz2oZ3sFSqLtz0evvbIVATNH/7m/jDLR6Jp6env4/E7RhMQYDPNA+ln/ABGPwbLO0HKlWk54/EU 
 txJjY693tMNClpKM8ATwtsWITWAgWkWcQ0Bj7PQvA1aBnAJiF4P18v3ekhmbHhyAR2/GxhygHFRqHc 
 GyEABMMGuIkxI82kOgsDwC9geYHTIjGuGBDAFWoTsJ/R65t83N9j8YqkuCVQ/qy1/X5DUL5EHBiCU6 
 YgKclwGDDtDT3BmU8oxICnf57hpd8aNmIEZgd4Atu/CugSG1yaichkYIqPlhFh/xg2AgVUtAob9lWj 
 mislHiVISbOXAAWEFZBOmiP/wCDAP3oWnHHS1+/ApcCugzBfpxX8LwBiFuTGWRt+BcORnO217FXsCA 
 evCwxN4gCEPlH0XEOJ8gD49hEXNqLgNWHMw5wWGEmAp5gqWq9ZTxaI8ALAVp0GlWRdMjsXw+ytqRIt 
 ddEhFhQ8sb8mQ8TltCGdEJAAe7AHITcDG1k1AYLZditx1teCexosFHoTnuPnpEAQxpQFcARaOhsJEI 
 ADzGWOodJ2uyyci1HXAUIFSmy+6kBRaZICQmuOpo12hsA3QsBN8mAkNeRUqhegvgtmeERw/RTwIdwY 
 BfRqwzCiJAH//Alf5CEx3xgBJTWE1iLkhEgaCwf8bg0D1szB4exFfLZ8oEDGv3KTYEQMYbAh9WMIEc 
 MLZUbloYIrkTpdm1wzgqDlK1jqeXM4nHxDD7Lrr6LqcXd/TYge2JbAh+zCmhrD8gwSTcPv3z+IvESb 
 2t3PAQrtbIIBEmC69/bP7+2cL5ZEkv/5sH3eq5PqDvkKBdfPlaZpb4M4D4oLtulyRFCqUgUMAA4EWu 
 iIHWOv2CCCgIX8TZbiVTPR8Ie7MxAGo8MpzIZW8BR/3t1MggIBQbKVSycNzpVI9VOP1RrOWOqD9DWD 
 CA2y3v27B0gApdosk5fF0ygvkfNG3eMZwAQDIPZSvvwn2CKscgfSAcnkPoUnPGBbGQDieoZHE3h+RD 
 D4FLYltDFnusoOgICKPyMgaIAjowVl/Edg8Um+FZvB0ExpTHjE+QguMnSfEZgJhf3oCfAbdd8A6QD9 
 BfxtFTIlkpZwC7Qa0wpD0ghE4iq7DjjanGWnIG5Tm6XaHK6giu12p+kdb+XxzIz2Dxs7NjXT0qA6QN 
 d22sql4A67pMzANKuhTo1KKNyrwU71Ri7cSqVqtDb+VUsVKGX5IZTLoe65YgP+2KpUi/DedqjVyxdx 
 7qnZrvqmDhe5WazCGCmmCh/lNOOzqUL8Jp10d7jfhseuHhK3tyri/Cb/9eBMv50rxYve5Um8guJlKp 
 Z4Cv7lQy+dKC3x2o8/1bCpVRVDVbgA4mDjgOl3fW8iPt0r3W4kzbzVAlGfHG8Cu0sQQAQGKdnhCDf4 
 XDGw335Qqr+in/W25UmtkQW8T+M3mMEN4wAiTn6AHKQAXfnc8Enb4vZXC323owfEmXauUG91as9zNN 
 VIlvGSndL+0SmaAZ73RjT83wKRTVQIJsxswizp8Bkw+hKBq28AJ1m91po3emAH8e5NMpePNIoCYajR 
 y5QyaJJIft6qxANo2+BWN5cqtRtPrf1AUtP6xolb1j7XqS/+LqsL0zzVKSP+Dqkf0zy9pAl2LO0Jco 
 eSDIOEEN3kX7DkWjuBzyhMDQqk7gH4CPHKGWVjqwAEsuwLzQeN9gJ/OyS0+rytonyKwXWAzQ+0NN4p 
 bbs6waFZdJI7gL483YGWAOW37n/sjxvQMpq1uKHpIdAHlTWtyBugATIMdPDA9JIE9HobSHmklgNbtb 
 RqqQBTcEKRMNj68gKKtDFR+0DTEZjZRBybkQPwl55lp6QiP8ATlGXJMhwQMmAooMCaPDsFIA+K4AKQ 
 SgX58gkhqscPqHTyF4jQMP8DBZEi34DvYK2gG8njQzobLa8KdzgfCzy+Mov6uHUPf7gbTEgh5ZTYSG 
 e3SSCK/OxtSaY4HkhxdU2O3oFM8D0Nir/BX9PkcYWkEeewh0zexUivykegDsgAh47iRc9dd6IbysOx 
 KaaZp2n8ExrmV6GtnTMqgoX7qckOTRiNKEHjg6oYxD2l+hJoadLlViA+bMTjlCBflbCqIcKCRjuDo4 
 QXQcMtA6WkmLGDjAKSvNYRmLW6pTATuXpKakPCUomnBCWDycNtKswGYouM5KmuiJiZ4GOERyIcFMPl 
 QomJGs/AnMxEinGeTSZMzgZZ8rNkQ0hYOQfz6RTi10wP9/9j/wkUxoXY2uFzwkxmfqgY/Oy7+LE8GW 
 mVdUjQh6+wRdrjEattHYgdwYPB8wYjmR+WL46/5FHkEDBuX3/PkI5EDHuf2Cn/K9qGyOYQuy3ELE8o 
 uiahWCxhiMI8MjDqEv341gLCA4hmmrnC8jsa2NrL/B7hqCwaLRyz0x3o9ABc4zaY5A9ERiC4KcXZXL 
 CN2scNv1sofuNDg8RnWcEj0jFsAsoEWgGQ3GkJiIj5K6yNDA43BSiHTQIVIgS4U7IOe/+EWf08Hg0i 
 Y7NAR2wI+praAnzCzQA5Az3fw+U5+btaMFw4TWKtfn4LM6XCLXmX9E5DJGjCWzkCaELmk3mgLmPBBt 
 vUZSrnnQvMCBC2A0y7F+HNK0wMa/BLt4Q4You0GvpmJCOEgaLC7kBRR2w9xF7ACZ4YgPhuk7GfMdkj 
 TEP/PmW8EGyM5gpthp8YMcTyF+wcO+Pesg+TdmKGw0wu6i3INsT8OH0FxBpbb/j3hv+8O6AHxQbSV9 
 uB1HgG7EpIDioiLZEKNICFkOa+nDdLkGIJ+YTApEFj881e0khXDOWOUG+e4o8lpeumpIomT77jnnGb 
 SoK14A3g4Z4MiEhgUpNB5BY6bmbRT2gDnlQfbDHvO5tOtkY3XXpH9f3GRJTqdrLEEeQfNLyTLhNurm 
 CsO2o+wP+EjrXt3dYRkLnN9OeSlwAurl4ymWxTh68quGP4me13mb5f4bKaXeBrvFTS6+eL6DDVrc4k 
 EsrN8ZfbPlWIxBTwuDaW+xQF91+PAg0/AS+C7ygHxc1YBLnTqX5jggDxjP+1+v7nBGanuK0NvFCX7P 
 KbJBQzg45CjwJILYcyhCgUYZNvhsjeogKWIM6zcVqtPNTYX0q9SOA8o/C48ntrtgh05Gz4SOttsgUA 
 9EoPhSLP4KOQFRAa0ty4ZdDgk9gi8VTT9PxrzBY7xBH8H3VGzP3gIJAHwR6BEoShAv5qxINgf9QBg/ 
 GmmQHAAo0sDRdM5EiacSKCpTb6GLkW2LtvKctjrEfRAEztFC4UigTM+/U0AfxIGF7CnAdgUWvbTR2K 
 NCuSA+MBkkyA+Yn9VC9j8BBWGYDKfDgGlJhjjIgwUddMC0fcFmwd2/YP6MlITXPiJ9v4JOG3ATruWq 
 nUkXTJ2kVhSyOIqrXAcT6KWRKYrVMKg1NjfD8iEorCQQWYcqegbifMgclKQ1v5kR4Dgv3oAyL6WZ6b 
 tisO6Gnro+2GzMIx4TAWEmoI99EcbfTjpCUw9qVIWLNHZsFKISHKW/wJr8w/afQtMtIW6gNpeOIh0e 
 fFQO00EGU5Wo5w1QDRRZuyl6UAoEWlp1qpQ0AK5GMBW0TKr4giwnSSJGGp7rnEUTv4Dfkb7nUH2uEJ 
 w+Ju6sTVgu4gaMmzANheAr+Ym7c69YL5JG4ZFPKoO+D8e+5GSkpImeJauAJN1QU1KVUpZSOEPTkaan 
 p6ezH+Bd4XS7koGUiCHtLj7JW1XrB2ebqTcEzqQKP/9JvboSZehfiPxDrULSsHIuVnl/jAYTDqqMHg 
 NDCWGoxMJUGs94kp1yYKyRQh5tEecYKWwKrucDYEAgjBJqoAAM4W3pgCVKAl35JHDGgYBxfdhKSNSf 
 iNyTj9JKUmcYVWQhalxHpXtwoU9i62aMGCcqQWNrEr80Sy5n5qkIYK3UOqGBKV8UJOBpLcLnLiSstu 
 ESU1iwjykWV7jqxoar5n0Lx/GVrI8L+mrDi1tjFDVoXjlgQDm5cU2waw3ZnAeLglKgsNoFGp6RdRKq 
 x+W2QAaUzNy3qdI4try/0bZXxMDOVaDi/lUtACJKau603U5b/m0WsDzqiZlgS+pQP1qhfVkOpHHkhU 
 VPlNdFEOOWA7eMoh+vUUNu0PAv31yMIUBZJj4AFD5nf7pCRw5V4RztHAcFN/G2VOGgttDSqr9wdfOS 
 IfVWFZOXy/FHTbwkEUo/pXkHZZE0qGQf1sUqWyIAEpMKFuGcGQta0FzQEs/FBLGn83aSIAgan0RhD8 
 wqO3KF2DXC+IfQFtBRHHN2796Jx0NtNf8/puAyZpbRL3b35LviL/yGHOYNDxeyrTeoluW2BFuIGVFl 
 C631IrWDQFrQGBFDmp+PN6cZMKVqSumLZyKhkK6WaEf6cWZJhI12x8LSSwvtDLgjPpow4a1+xsrhr9 
 aytsxbSGNkdbEm/40AAMe/oGN/p4F/DVYwkTmE0XTC/hB0+csXKlvqMl/aRS/djfoZ4mV78lcgYSs6 
 vbCisSn/oHI7fVgF6gdJOElJXmBJoPqg17AAKSwGg6ZLdT5ghpxxFSEBTnhC5sUMTMCqONl3OFiLOn 
 7FUE19pLthJbipD/GZb8AUsD+l7AA5xLoIIfG7JPzyHpGRMVgmlQCDkzb0P9PFlNuroP2+6IORuj8W 
 fz9I0LGVb9BlP5eBIqq6jBriH8R/WTXQLb9TrJMUlM5+ocMuT9/L6MDHXFcjgxpAx1yyAq36BGkJ4d 
 cQJfUBIfpEdK/r9Zb4DnBxmiS1rDOleP+OP+azec7Xscl0grLBFJaD7iZ/AwRAtmg5ztlhvcQSoZxM 
 zXErNmy4LlEGbtO4kMlQSDFQ/xPCHwgcS4FBXRXFZ7aFpID/qOogD4tg/NU8OiNmrkw3cI7NeD1eKI 
 uggGYB8wZVvPA+zKgkoXX1g3Q7SKQgW60NiMKq19IjaleP7bxwlczVLjBqfejqDpJMepUorrqyIiRr 
 RTl8ZqhUUoOhnhMV2MuNyp7IDGmlST8ZfP6j17n/dVJKgwFpwS0QulkFeSxZGC3f7HK1nzVdce8eMW 
 o02k+ub9kLqrpTexVyATVaTytrlPpgTKaer0ipY9UQa5NsMn5ZeiFa+okLkgWjILaRoL7iNbMfBGgt 
 sDiKkRNIx1IODW9Rr84hlqr8VcJJ6iFGldHxek12WaB9JTHhuuhMXX+XhpcrbOTl0Z5glJVX9AGlWq 
 ql2tKhrzSXd8Y8g5EEhl1Xxpc0KhzebsU3Rfhg9NJYBWjtkDBouN3BL1GPKXJyYLp56ZbvEdlLpeXU 
 bNk+IKuM7/kGjJKz38fmVOqAbLLDS8irav8uUotbasTHL/lbk0F0VX4apt/Cl1bh3QVvKaRAv8Ku8p 
 wNWVMV8GqbU6wVmD/YAIX66KuDnmp9fmULo2HG+nqME8f/fmNUdKUTP39e8k7wB1vCP1x8hT6B74M4 
 tyM0njWf87camSMOS4NBHSBzgxCPX9rS+f/Pb9XowqwOaQTenqXhJQOSEEfh/hFKEX68qGC/xZwdT6 
 KDmlr9tkVumcfeC8oTnlzXv2Oa/efYI70CZBR5Emp9H8jn5zCNRbKTS9SIQbJ7jbkLqiG7Rl8NyaQO 
 AIxgfc2MRSUGwKwpeEk8b3j6MI5hmKk8+94yjo/SYlkKTYytPwgTdRgthn6HSqLYXylzJEEEglsHKk 
 +Sxehx09AMgEH3fRHLo88rZOSRlfwsSFEUF+z2awBJ7MyHg0yN/r057fc9e8lPtKek/i3+EhrAJwz0 
 rkZoOOsHLyeW3MKo2sB/MSP4A1lUhKWRGXdj+gEB8ttkHZZrugVrVw5zMJ7Z05MLuVSOJi1DqKmuJN 
 8HIbDl+LB2B6yppU6H9gBPGJmM42Jh8+ioIsMUUgBXukIfWBpNIVVSXhnI7fAp8zwXUXwcCF+yKjsj 
 3CBPcYMAofYFJEBxsdQEQCMlTPwapUVv2bWNNgccakFI10lhKeimbtuDmBLotMoWjylnDZJzNGlIgL 
 eqHMwJRK5HPDEn40i1Ui1hAnJSgcwg9orH+GhLHigBkCdAuEHEcQTxbGeBd5w0rEb1V4X8PlFfE26d 
 IIcLq7myA1iKYoZ6SMYqAAB5pG0W0xKIeE9Ju0kmEj66V6UgmSSXyCHzP7+g+ATuxWRAyyFiVDQADs 
 W+MuPAlKoly46oInPIiNGmT0Y7wdTV1pdmbeSIJWEDcOaIJZoFPNFmWc+CbCAXwA6+kZ/mL+niv77m 
 sZzfQ/vgWDYFX1hPNO1WsKTCBMqQVLLFBGamlrFU/NAlt5o/mAW+gZYdIRlZsFxjjOTBrdS5BPAEMZ 
 vDKhq73yOMqwFtzAx2nLhSwPrKs6kwil0mO1a4dQX1WS3UJ7e6v0UDtUbXiqSRISD2UvGLH3RVkyiB 
 5pKPh3HIpgq7wKqopLTIeA7vCXU3zC+urZ4F2C2PqU0KVV04QJJXOKDa4uU6p4rtT7SBkTEu74mAi1 
 K9c1wacC2eSLROwtMmH2hrXK+VpiL/qAyJf0uoGc67oAkPh+7qxxADCv8c3MhNIgbyZFBqaJKod7FU 
 tDv2E799U6W+Eih4WNuWPL/xkf3ZKF/Bhuu1uUR0WTQeHbztXjnyYIa5OpS7UMpvvPF3NTRfrBc6pJ 
 hil5DDQ6LgF4f89utjBhA3rLXWeA6BymbAjkuZ5afpAngz7ilhnXOrUPcxPFbbxaenD38t9NqJxGV7 
 1yMOhxUvmiRIIeifC+RdJoWmWVychneQaM5CSuVAACnRCNncSkwfLUFh14OAEuLf6FiXxO8ZlsuZGN 
 pUjpfDhEgKWDnrRb4Zll8zObm0oFd/eSgR6TYLno66i0YAFMTNf1zcp7n7402PiWlR7DIBe1wyhEGa 
 79KkmhrjdSuUo7791kQTCvpYDdNlJETUTEaLB5BLdFREQDE/J+1x/59u0Tasyc152d2ik55/dAEwRt 
 U3oy6nzQF+7JAu6rA2LVsOGHFeoq+vphdyfvgMmK5+E8uMWbRQp5PAGbRgQsL6Ad//4Ob/33UJX7gQ 
 yfOVWkHcGHUHRekphYWYQvDUc7aYNa58CMSg5cr/XXLjxKjY3jki4HHlNaX+Ve10Ke0NFPt3GB/s1m 
 ZL9x6Noya+aoaQqAihP0LUQ/nj8vvw3gHyTkvtDOtCMT1NByijDV83kpLGnwi4etll5Th6cmAc8R1x 
 xlufki77/jiy4Pd35Wa/XBJvl2Of30pLi+DfDIKQLoUL1FvffiluaBBk4EgfqAZY+gu8sGcFsccper 
 KL7IZSjj7UvSkhpSbXA2tKkuYLxakoAcpv1eQnMHS6R28LQuwkeZWCp2Kgo6rMiaW1EriwgwNM/jpU 
 tmEho5yVY+UHDmFpyQ+UBZDXXkYRIDq5K9OGaBgLL45TFUe+mS7Hh3cQfLn0JdzAYuaKC9IvZJmR13 
 VVLsyL4QC7gh9drv5Mo9iy4O6sL1wX5hzf1Sh/pEh/j3fC3IHOZmrAAD7Rxrm0vCngKFMvtb8jogTH 
 zTP2dSKE0QkaPULUqBMtrNIeGsAut4EIAOW5elGf8XHQpQN8BPyX4jDw9Y3X+4NikLZC2VLKDfeIEE 
 iBesf4RvKRnQYnjTQ7BGllltiHo25o9Zy/9FnkxGg32dlJwof4n6/Lwmsb/lKXgr4GBXBXZRP15fbe 
 lHhXjpZpalawAgjTlYJdrHyST08qhJPXso/eBraG4fMF891aSrrlDzjpbjw5USRJrenE3WXbsv5jSO 
 eSJI9EG4onezwmAoh4qu/WWC84gvP+rS4oXFwVLVwNxwuoDKr17AgplZuSoJpS3SXDCrFUu72gWHoR 
 2yE4yuH1bguvldQBLYtgY7z/FJP6xAbWhHB8M7AR+lFRlgWwkHn6hDqjqpPGUB/ipDe1QJr7CQ6kSJ 
 +rTMuQif63IqlSJ6R3vzMoPdeQrzlULjWu0AXJTOqTpDi0YoO0Xstl2s9cNxTDl5qvAJ0d8GC5hkOC 
 j8XYZGSfbprB3TFexBUhNBfKgGwho8fTgFqyynhosMHX+qj7yO4uMxJDuKCUf/KSH0XuoVtr0Vt5Zp 
 WXamtUjyGx/xem/0rxWDXq90knHAlGDSb8Hes0WRtZv2qOEzmGDArNJwyoevq+UdzIBx6Islnai/PR 
 XPoVnPLjPaOGHQjuGZ2il0YkhhI7i9N6IceoN6rQuJLB/5RITGyTM9jxKC/jAF2SdHpnxMUpVS0/jq 
 Ovz9EUfJ/pTqZL7TnWb5bVqJIDVzwtvqAUtPLhTSSIX7B6ZPF+R/V7vurmO2Xfjw147UA4dwudPl9Z 
 UTFckVjbbXVx2rZyb+vm7JALf2GuPV6upIXWI+LXyKmJHGxKJHvaxNkGc0NFXjwAp5f8PadX+rVO7/ 
 QvTuqesB+AdB+8CYUGl9Bi96dgzKkJhwau9G8sIfhkaaBL+FDL80UpPw34iyzXhPJd6BKiOE0qmwV6 
 nJSWFUQCah5cH5e7nte2Q/1tQAzjhBJFFemgHIW/g1FIx12OK80+qFmieDqZHQtHnp2kqgCz7Xy/Us 
 d879LKiKYCmY/0h7olod/rEJOrob6aYBMijZwp7EGjbyWSfWfE4CAAbuIPcNnR9+2SJkhUm5Pqj0lo 
 +CcsHoH4XLgCJJxqyHj9pzSW43Zb/6HOuVcHz8qs7yqYv7PVBcSezwBTEznpPp/nzLRB4l0N2v+O9k 
 TfAGYdMUvurlR0lMnpYEkvM8duGeXj5DIF3eClRdEqXIF7EL41mR+LZ0NROYxPkjyRwPv5ttrPuHZx 
 sEKRga6chMtvqenT74zwjF40Mb+ZNecKKOpLnpTNEQcfkLm9KP+9Bpow9LoDSGwEUtLRreuFT7v299 
 18aFgzS/ao75IIikPbq4cO5HIBHcsugZe8RFOUxGk7FNgj+Kb8yD787MuKzjoH/InqZVLWZWLQQp0x 
 /XlwMNFAaFkN1aXMtIkP0I/qbedrK7dlHMi74BMc0gybaWNNqP+TjnUfDHMsjjNfUMs4LswlXshL89 
 PZqc/oD06oyZ9R7QDz5CQsJ2UY57xmdwbzkB5qAXxSNh0I5kvZMuvXidyqk4RFMnHgaPKz/B6q5eGX 
 MVb2RRaKBB35YdTUAD/s5G/m8P55S+XJ6Lx0c5nc3ILzE+mdALvwrxOgOomp+399Qw1SRnEbJfuk7s 
 4Y4lZdBNVWe1aOE+doYbZ9BNTmU03lvnm4mE18ntjUSMfuH9FPnAXK1ZUi1De4Nw/FxCcVkBwPxUQ2 
 VztGkNiLWASCRtWomZ4Q56amL8Wq9L+aTXKH/B/VHireYYITsH3nSPLw/EleyWa7S68/PUKujSqiw5 
 rdNXVrSEdhcU9cPxKc6us+XpqU1LA1jChaf8Hwfn7RbmNjNBZGfulKUIBfasaIj8Q2SpWakvJ4rNc3 
 T2K9JVNQ52gv2IOXsNZikDp0b4SdfpuDlc9HsvXkkA7F50k+Ydzwfli/VQ0tx5/h76m6bdr8C/hjV+ 
 fBd/eAzHT7aaLNQBDhkcHFhFdtde+gGmjLQ5DbdKR0lOxOL18Jen5rNHlpngkKzE9S3rghhrjUxNl0 
 p0duhRouloYHxfxpSH4En45ur8D5jgOfPucaHJmICan8HXmPDDySWEM095jGt9bq40qqdfYY3iyF66 
 kOFBAaQCvDRHUZrq7/02IvmrqH/SklPszcTmV8KikRFC9ujDmeBGedYH6EgHHYSIsnHCWWoPkigW9R 
 U0RGsL6EfDBaEwD6qONg9c8KPWGb9zDaVYYU4cxPS1ANJHVTlAq3dEFSoxcyi/Xy+/kl17+JBqF6Re 
 WTpBp7mnWZTRwq5A+WYEfGr5LWJwxlHJK8YJXeMZGj3KkDDU2/+upUHoL/Aqcxr+UwLiUBv1hsuJ8s 
 8ljKYkJ+cE/yEwg9pdEAVrof5BPUHM1cADd4GoUBt/8pL3P4fwmhy/iRLafAFDWTQ8Jb20cJNJXBJ4 
 lHqAuuaZmVHGgbMywLOhsaBBdHYjSKPQdyw7gG2vhRTXCeQHHN5RHezr8PcoSUrj9vxcgVKWMcsZLb 
 1or2skml+lJ12yhiNTJ4QF4RFWewNmyEDbNaDbiImedVbcjiBdrSlQ6KyXONjR3mYdQ30cprm++sD5 
 PAlhUkyafR1GIDvrUPzqKdgkmehGWAuxs93/FMpdDgmrwUxrGZrLBza1AQpb56XzUSqV/GrS8oOlVp 
 HE8EmwgNN55rEOi1WmRBXp+dvAT3X70hzuVmNeE5Ek5KdRQ1wFcDeqb/3538BVjZpVGuBTE1Ly5598 
 rAdecbP5Hto9aTK1C+K19VRA+BkrZuCE8rUZQPDBxFysB3mSGjSZ8AO5GU3GLX7kCC5Y4Tbk3pB/oM 
 Jxx6Ip4ClgZPLcDe5hIgX06l4+44sawJl1jWkilEtAig2rdCvYFz8PX71jh2x/XANSvATebga0PNv4 
 QiJZfyu2rv9C5QCjroXFiu9FxDUrHPeKUCTpeDO/GlIvE4c0B8AX32PpZ8PQQ3vMG82yS3YXP6bLca 
 XGDNg/3CCfF6s2qn5g+8qG2h4sFHdCwufgcuKrfKI+FbE9dK4j/j5Say+t1niZi9RciyqXaOGDOylX 
 J5xXxeBEQSFx9hD7a/weL278613ZW4m4+C0ZfLF2X76P/aXoNVbqfxnrOL5r+4vbz35fqyjHlTq4m+ 
 vIaavPVEuoLlyV/dRn76WG5y9ckf4214yIyKFSAIrzaSMHt5XwqZpirsC7VhuNQGopKSpnb70vCL4/ 
 0j/0DSaJgS1YxP7tIpOH0i/3HXsOVmOO1hOU/dS90qJ4WP2kuQfuZo6GuiXL4UBsnetSFWsw/xw5R7 
 uuruZB81B7NUa3Oc2k0ZGbyJTVIwF3wHbDnwErSTpTiLnrCSIEXs6b0g8Z2kAYbrfZTdoVNw2r6Wdp 
 U5GyECR8EcJj1mVk0yLeeB1BeHM8gIxJatjRlkv0M9JacsHRpJyP+Jkxf+F+K9+VA1dzfvLnuioN37 
 sNg+jLa84dal0hG/vdFj0Lig+uOxRn/KocsrpjYmKiSRf+v1qY5/uOFBT8+Ea7b1spRkKtkuRAkldj 
 sQiHCVzyoujIXzGftKyr/VfP5Si3813f56GzoZ9hUeRMkCZZhuYLvYyblV1qugP/I47giPIUgSvVak 
 hpA5f1P6kVtKZKfMaC9RtDJ79pEt0PAd4eSMKAGK9JIYQxfSgojijN69ATfhs3woI3mSg3llAEsQma 
 1yAS1l7zQ8N3b8EZ1MNsVQB2GKH7J9qFaJI3OwUDs0eshZcTwrRyDMbS1pOJpeIoBvfkVbnbNcQbhS 
 Uu7m9OdeO2OrysnVv7JaZV/OWQ2JtdQsiMUdcrrrCUr7X5VoTyi3ldaYqnDXjjgDodStCca30awZ82 
 05z+UQwMYOfbvqRa9dGhcd4Dkcn5Ppdi/r37Pp3ZO029qor861qIXDpo3zf57vrXm/q2fF7Bec7NVY 
 L8l6dCndxxLnb6Cg6fVy7/lG2i1F+XoD0wgh5oEGxpJAqk4FcXccSgJWq4meOk6cOGdAe1YQG+clVb 
 id8crR9ykPS6NYX4ispI3i1Mf6CAHyhToHNuva/L/43v2h+X3Ko/d6PPVSGz9KFEtJ4z/USxWEimXq 
 xBVg+PL4CWC8Q/KD4UVv5itBFmgSHk7eNw1gBN3kpz5WezccR4ilOADow6tz1XDJnLJsEFkvHICSoK 
 sy5jA1ijAqjE9ud/nlqGy2BZCv84XRInpOltCZkGDXhI1F18//S9ImovX7ullzunle9dObuneX/0bX 
 g4FJckQPkKwwNbHITX8fmwzvppjQOvObUlqW1byMNxFaorVL79L++yMK752WFcY/nWF9/nC/LlwJE5 
 zgB2a09LpfLybJEfqS9dCMsNlbj3dr/CaQnXz6+8q/J9+V4d0DzF6fSJMMndJ+IJp08X3NJy/mOGRs 
 Fjklxaor1RMrBh0+Fh660avh2Fev4jZ3OsBg5pD+W10EAGfHUA3KkvpBxJgysxgA2DqMhSN7nWDNx+ 
 fXKAMdRa50d6Hho/gqf0BaLzgyt0iYEA9FHQBogkxHb71b4GTAlitcYLAAJ9WLX2V3ncCmEV618kJ+ 
 dQ3XJzQUHOD/HckOr2r+ux+YPkObowBvGnxK4L/8GZLGZrucsvTt0NcuNzyDDtcnfCD+6w1SvRfuNf 
 6pBBZRl96CQgEIj86f8UDOqcuXcGLbno2/5P4gHqB9MmgSsTm8u0HF99o8Purw7/fv7jg+3VFFAZof 
 r9o8vvSfnIp+gXvBV+ZiTrjF579ZDn/Xnr9080VcnzzCvLzezfRT2dvJv9ntPvhqyHQpn5SxYP8YiQ 
 NCNQESHVmvgAWBZBAAu11y98mAsfKnz9mTP+mW423i5V4Mgx/eZpxJCWY4A8ACXjVPDzaYMIgnvp+D 
 3xI0ab/Hth45tgMNJj3dXH3POmG6ol8obpbT/LBxjH8yj1X3tvB3MaXNuaT5ro3+REsxvvTvis4q0S 
 6QmV8dO5sltj9e6Yye2O7GdOLiapOEpnSx9z24rLc0QebI7BfrqaVufW+2xwmMmVyP75PWFbzeMWz7 
 xWi8ViCdDcsOeNLsNejGt2Q2c+1DoVl+I02jt3tQ9nna/XGLdo8TFio9qLhy03fP3f8YphoNS1dvrj 
 1mA7OO0sz2ylSsUE6uIj1D++tnpg9rqau1sFeyr2ziUM5O3lgo1nSGQqx3CGeKYdTPXFete25+4BpM 
 G233pq2WqkRj/d9y9AibDbEHnjvoPkw7/ua3OvDlh4OV8/mlmuYidbYHOvbRBPvh6zo2m9EahtNtyr 
 0ZyEVnr8bDc413y+9d/Iej4erhLs0a57sX2cu2uIJkLEE02MTg/TgI5NjTE5bqxEGtMibj17S3a4tk 
 ub8h9CJ3puTo0LMFwrbq+VmsGKYsYHj1jEYf3C1hnHfN/umIY/noxV7dhRePfeV7sN0aSLDfIEtpA8 
 eS3X5UGRs7YKb91NegXoLiUem4uHq3UWoEs3s/AW62WMXr1mrZ3jgp+u7xXo/cvX9u6Hrwy/mW/a36 
 GDzwr4/BLP7iO2hbqo74q5Om1kWIxtLfjXpsR6K5A0Vq3AoU4c0LVbD1L5xZ/fsopu7UiwwWYbqHB+ 
 sDjqL+K76WV21IkLkvk21X47Feo7cTeftdMdP9bf79MeYcpX7PvHhZd85uI3zO3OuVI9FGt5Ucd7xm 
 /oGylVtd7zJbY41mYcHV4txl7yR5CtbGTaj+cq6N+15vUIvUS8NnuuVoPnN4AqPfBTjbm5eN3NfYbq 
 bGNwV+93ko/6aydtsnFDj4qmAd0/F+vvo6yLm7tUP9ux80fnc38d9/KHj9XWmw4T9rZOYrsqOWBXM2 
 reNTquD6bvbGmN2aaoxfjlkTKRtO3fVvUsuFO0EooZVNV7rvznM1dRD6lgz37XYPc0cO4XcYNsk6xX 
 L2pUbMIXW3moyMVYh4t9ZiiHPfuQfu9M7cRow24pdYWZttRNsaOQJPdicC+7hY+t5WK1byUTP5B06L 
 ZVgiK0dnFSj9d74HL+XPMGa9zn93Gw23i31iD/STY182Yw7n9xHyOWH3ddzNRmxW3g1eljn0JYJzfv 
 70GE/WkyrfcueWb07Rm8d7l0o9UaNXHnQ6WUGhpi5NBgk517Ag+mE+MyPYl5v6KFdr5AZgfd6RbobL 
 a3fwq1BJLjcHPeNdbQaF+9Wb4U878w6nXWxEqgfX7Kxe+P+/W7YSNe2gWd/0jF98+Xpj/anw3kgYy1 
 6Op4N6Vw7HMmG995Pb24RynHt5GfUug6MyARHV9zTQf6wSDfuwkfz58TtiXPlZGtCBqsf3rfQvrG1O 
 3tJMXB8CZaS1t1hF36/dwULIXt3Z0je9R3Z6lE0hWq0qbymSGeJWjkrJTGw6fJud8+ZH9nHxm70mFt 
 s6O7BzfqqfkPyYz5o12aLQqQ78sX81rnPnTX4eL/F+tHdfFRes1R/Vr+rtK0m32QV/mi8ie7XbTNra 
 Dwcnknvgj6OjTYyMtlU2FkjVxpXYrQZGPtth3HVvfOUzeTRm4p1GpXe3H+kfeHuKu+MN8XUdpQw9zr 
 jaOowr3ZjZeoj7QnGErbSeyjfmOwC/ocpmZwCLnOls9bsZL8TKpbFplwq16ZhR978vH41TEV7bnZoB 
 LqLVD1szNhilciyPY35TDWnzS3med82E2RHlAC0wIvh7W22fLOVj7kMnXxmONrv72dNxW31jfW+bD4 
 O5qjZmLPPS8tBKfFeNBYaM4+lNX/43OWGgr3nLM4apX32w/FWIYf0JO4smfjnoK9rN86TxenI1umSH 
 9H45D1Abu63+cKHPxXjDCzvANKTzSenlVfjofcaMR/LL3d3PTpXSwdM8wr5Ek6Pqvw8bLXZwJNWPCg 
 W5p/V+HDkdtSyud3k2Ina0xlxsGQ7ht6+Zl9P9gmTJZKwTqL3tfcQ2ClsQMgnhJr1bfwyKk+tqUnA1 
 nax0eQgz2e620z4jjabDjuz39j17rdjY89L9X2pvJMzx6oRl38/tB7MA87sybhtDmOltPXdZYaT6nJ 
 rnIvJl+o+Npu90/6Ny3A3FpLWF6PBtcxzq4orla0696Y0N7D6ZmuLaXhgpvMebeZ681D+ZeNpBEw5y 
 531+HzXyXws23P3Q7dWGARMe0/jU7hvrUef1LJnXO+WuY9+d006354/XDvHpPpif/Avk5OD78VpL40 
 N7MTanDQF/1YMTgIZurlYiMZdrBfzpues3d8NuKr2SfX4kX92LHqBbJ4cbxZGMM+C9c0TKG5e42Kkd 
 cyUo1n3dp4oTwr24mzr3fec7WqyWbPz7srg2HiobEwOWoyISXHt9m3cUXcuXPjcpgxNkcncJRb5SrQ 
 jTN4M3hjvDYwTxRSZt24td9RLO2K/W65zhXgy0OWW+ZU4/HRWV5Wmsf5Ke6xcpxhp+31OT2TzUAzXa 
 qDvSyPU8+zfOtXgcLztsPEZK0xSNt59tIRymXc2v6g5a7uooerte91shVszx0be48wuo10n6enY3Xt 
 3IUd7QtTBsv/ssR3BVff4F0F3v9l7MIkLseF0vkXofMuwiN5t7xrt5SAZJe/CW+Hd6rbHcqXNs602c 
 gd52vhZfyhVrWlbY9xqTKcPx5WN9L/mk1Uquus9l119MpDwLSjSvJ6sMk5T7d24MPV7OS4XWG/iomu 
 4ElnWMageBb4a3RoKnmV9HTo4XDGHeZDfAwnsmTy4Du/joHnZKfTvgnn6rkuXuefhwLQrfohh8TNas 
 foGvkCO5rcxMbHzVxbDj71bCDh2g4oYGHvaxW2mtZm7k+axJ3xni0yyh001GBs3qhk+Mg23J6/3gjc 
 2nYbvu7N4+G2UZ+32vXvkGYW21oq39zo0u0v5abPqzAXdK3Lq4cL7UGc+M/SM8Ur6fdbM+0vFpHnQn 
 0ySd55PNka9vh75bqdqaY9zy1aJXseYYSlZb/iXwuG1t3rtpS0x/tB0bj/rn50tdUyNQwNXwBHvDNm 
 Kv9uIA63U8Blys4+u0zrNfb7VbPXQ6q5VfW33ls1YspALRXdrh3VUPHQHc3vYvChuuyXjwucWXAWH4 
 /195LW374+dfGwRT9Zc78+pXae/90TsnWM47pjPV1OfZXcI5CrttDmzt7MD08sh9LxZl8zWqNt/Nzd 
 9lAptqmZ5X03ewoW5r/K5OY4dMaBKRXN3MQmKaXob4YYDyudguawhTCX8w41zzIy99tax8h4Vx1neW 
 5sUts/J+ku9kWq1/XfdRtRIhvyxabBjC3c3Nnsik+l/Vj+LzVfn4KGa8tirhnIyT8V3wfuSZ3CM1A3 
 1bq0+Z6YvHua+Z6vmO+32kjHER/zgo/aSNAznvOhjqJizO5gG7t1vhjD9PPclDLVgtiNOmvP7fN3XF 
 0pG+8hhN995smUrm75bVw+91GD1zhgb4md/HwjSrGAX3kNkrFR599vtlNB6yNoiA8cim2cPxc7mORo 
 zhOeZ3ZrmOKfDbUjOYyZgXqyp0tDujQvBz62p8ezmx62lv5v0vTurx3gslCxXUi3/asymXqfmpmPPf 
 D676wtxbqDnL9S6ObPsgQI3W3Nv2Vw+VWTWrwMmV2kElikusw3aDLXQKFCnRonIPNxxkPTDKnhfXWR 
 q6dAuyx3ep4FkyRd3TEyZBLf8dJGTEbeczVd7X67EDchhNmL2jPP8Czu3lZcdU71JLXa1A/shxF5C6 
 +yi6dvWfSFzPzy4j80Kwb2bMlETajIIriLB4XyVuXcH06axIbONr2vu93t3arAQXDFL5HNdnq3LTi9 
 f/xRcEceLILrv+fxdYBl6Hwofm+Igmgh1E+7xsunMTFJkZjKbRCbduufdxQUNltBwO/eZk823WbPuS 
 zO15UN1EzWbhvus5e3zLu9h462us5Fee6ZJW7gDFHa4NjRXi07Tx0PiPuQ0rzzT/iY8abge5jVrOj/ 
 Y2CsLb7VjDhVaIfsswQ0ajOP96DUal5nGZtegmt1NK/5Svm/woXsq7g2EjGQsu3kw+F/CjWjJleM+p 
 oUjF1nWUuPxy0qMWyv2nJ8bdrnx4vhOby2GQdPifMi7W2FLqRuKDqNM0vuwdRcs78vi2mPbUq+duyP 
 Zmda69vuR/S4XqC1mrrDRknDR4ZW5NZ527Ok313rz7jJ778L+YKzg452rUcPOGBoxOlxv1gulY2hRa 
 AcKEedbK+tbG929e7rndtiNw6zR6zRaKP515Tl8xBeiwfWanhasMeesum60q1SQt1nr1uluE3voRT1 
 Jvme0v7T37ja7EbYLYzP06tyzgwhHO4/erSfEvXSjQw/F1e0joze9bE26x3gkGuPM2ZnVPz724h/3n 
 tAbVycrDOcxhCuJ12MMbKaccd4wmQKVcCtay06n2UmmUJgMhw+z9Is77WTebPwwE/A24sfYp2VviPF 
 ibNtNvefGiZckUyznSzXLzmdvz0OJWKAmprP+Chfa2J59h1Qp9eJelNfdt3SsHWJGNmu7f99LCs6XY 
 CoUMIVbGc5fTZsH760DvxsOO4btZ3HwXL2fJT4qzZqDff5Mj4T0yyjadIQjo8bEO6T9K/c79W4YRA2 
 NprO7mroD8b0v4XXcBTIiPaoVCuNMNhjrD6YvjWqKGk8OIzJCHplczmn4DE5qr1XjDnhhns9WAhitz 
 4JnkOVe3Hbja9/Wyppdn6V8mdq2yimPhfUM6rkHY3OwSxrdB49zXu5UgR236I/6TIcZmVOOqrO7jGZ 
 9DzRlEvvL7O75hd+NXeldJ5xl15w9EZoOKm+NER80GRyd54dk+xihyW77Y+0x3MU2tl7N+GwOlx7Ck 
 wXVvvPnm1bDKGUv9I11epu09cyjuzujlRpmvDR5T9PV7DyZjpvtlYR1vDqsspZO88O/bNxt3vv28tj 
 KB/ufTCYezbjmfW+72jfYSlzbHC8I01zseTNzV6aBXCaTaz9HrftJhHZl5/zCLYz68wpls4zGU0Mk7 
 BKim8gbvcoLZPDBYnbul7nirDaz1ZolV3xamgxswmy8OTTJ/GpbEah4nvNObE1LcrPrGT2ZTybbX8f 
 eRAObi1ZW09L+zvr5Pp2tc3SrsV11Vx/ChGx2ux/mXj7zMkm1Y8Hq5qETSRjuooUHttDyPazMbHkxa 
 L7lszz3NtzPvNXqPp3v2c3PBaHxmYqPhlHTQ9zadH68jXqTXHPUGzOrSbSQW3zGPS/v9dfYK1eYi55 
 JK/PhWscZpjDy5B6EB3ZtH5cKxRffnh41Qv1ac5QQmX64dreq1Z3D5iiZXEzf84XdJBNLPbxVPzsL4 
 y53KIi26MISc9GjivXNb42+Nt56lOGu/ezjEkavI1goVPJM32SnPAUvRR/Fdu/Z7qpyEXcj0hr7t8m 
 VvbdpZ+Jh6zDVSdTmFWOT7/HuZXmfEAu+bLhFV52j0qg/vTdXM/dJs33Af7TKb61Ea82+urPzzuu2Z 
 yWXImPp93YxX6j0PHW1G/fe5ZzclYqbh4wtnBcfJiZn1rN6CQ6r/eSb8PIZenhrzEup5V3IyvTfB1w 
 sd5+Lloz56ew1k3Y1yWWg4d1s/ZFcrjMxpHqvb2/x/softh0fjJGZ/cVTsTudbk8kMIw0o2tjOpXIG 
 TuvLo7b2RZcfGMYeQ9vzPae86/nGcd0lEkckvfd1WKYFOqL3XgwtvsCh6whEH7bVFvT+f5DeA18pO4 
 30S0/rE7aO4vjOHxfm8fF+tKQDsY77HrAkv51qcP2jQOx7bSa9zHDojyuWkvpiG9RvfO9fTJdS7XyU 
 QgZU41xzyg2RtWOha5HGGazMiRDdLDYqk0Xk0ZsVbPVhtH+i93mM35SpUiiEl7aN9U1GXt3imF+EmV 
 nsWI00Uk1Xhzk2JxKicbCznkIZT9meeei7hMGvXIiFfMm0tkekwvsCu+Ae/aMnbe50sBgfEtnxs3Se 
 6L5xvkto1JqW70LvuSHpLk6Yp18th4KN82lZsVeDaej7sAuxj5EWWswv0znnORx0vePXE77S8yYLKQ 
 tYrOTvLet7CXK3nzZmd9CA6PY50t8LBLuUuvkoFp01KkDb62IQrzdnQXerJ+LTpdrG3cfg/LsjmPK9 
 UjeHVjMmfZx205sPqt3fPuuTvnixbeK6+XVeh83ZOdlbl67I4XF60fkzmd/fa/5N1zdaKLiMyPLkvb 
 1IDLcVTb7qKO+vJu7vAe/0diMpCnSEq91IlTNFnurHgNxW7frDgQm5Xq+Vqi2LMd08rnRt+UNr4yNe 
 W4MC5ajF/CbIZFO7PvzAJ9oLIVpVBgfqGDYZ7PXC+1F4nnkcW624YVlfXjZVMLbzV1zF5o8BPLjZ1M 
 6EE35OFMskykY80tT3vFc3753euZO464WODQfWqXdS8YQrhbm+0pmuCUd91RrFxjWg5/t5+Cdtdaer 
 QPsiE7U4m+B3qCRmQ58wH+KGD2t9l1qfkg5Xvk4uZpMRfchHiv53u9JQ9XeaZqcjRff2P0wqbuGhoB 
 t3rOn9vX1kK01N3Y+X1uIpHPlNa+fs4tAqz0xUXfWnqFjMDZbvHftjmfdZKedcJZquYqz365sA2/9n 
 In1B8bs/fzFGrCPXbHanIybI8FwKyiE3rN91yqbeV9lCkkf8/HWdUbJusedGXz6RIPfF1yQ98fn6S5 
 i2ZtiwK/bTluVen5iMa0i7RVvXFjDu+krZ5nRL29lpnJnSAvWZrq2qmwXbboxtmUOH6PFq/hsmjab7 
 C7oA9QchvvVh509u+t2TX33M9cD7tv8bdMpON2lQPiVc9gMleHHcHKfqnodS8GZ4hyFpfU1cZyOLUu 
 XwZu/Fz9sjkZ2tetx9ljclWxPckNzq1OGOqCwoS27gdnrf06kK2+7T8dwO0t9tPsf9/Vnxz5avS8+5 
 OKT9ZyNdXaN5nO4PgCmWdxhCoRenMfXsrGznFCzjCH2TB5cHzt6vB57U+nZZyjtrpeLg83z2+j9UDF 
 /xHsPnIWM9Mj1YG9LHdxV42s4Xe0/WD38zGizUuNRaOgxzO9igj/NZfPt7EuKtXWDd9NtbW7xdJ05d 
 9Ij0B9kaJAHgvRjGExOnNtyTnhzxzvVtOFzTFPx51K6askYOox7kZ2UfN5moeMQxcp6nDY8jOrBgan 
 iGgRjo83iIZ4a+BuepGd4P7G9c6aspVxr9Z3116gpMDZP/TXxAHzN5MFy5172OpOWO7K48zn8b7OaO 
 /3+0WC8DrI2zzhr0bQvyrgG+fBx2DHtqh+rYyew5Ub52bq0bRxTiWfr1FayAUieUOh1nzS8RHvFu2C 
 9+XyMRC3rlD00ixcoF1/hXL4pk6XjkX1qMEgHQr783hiY21tcwx/YD7lnf3M+a9H88GP3GcrHHjZZX 
 yrWSNtM/W1qNCu+z3fhrjks2BqTTqcRDbcDs5Z/mn7vb8RRrRcYRifd3dg+9sxely8dkX837h6yDzX 
 DOJemjy6vYwuWv5sLzdh4pQuc0H1nF0hHX4RGgK1Srk4VCAdHODOJuT4O7KFrCNfMg1pgaB9w+/t4a 
 8o6ipt1IZ6NzZKH1cvDXWHmau5yhVI70yDd6Zf6Q9I6jyweRtZOpuUKD5mXg3ubbZEphzM+Ze7KLpO 
 j9pry8Y2PZNyxqPl69317qj7fmHIv6Zg5DXxgZluM13bLQc/Vf7h3e55zQ3p0n3JVs61IdJwuLvh4c 
 9qfzF/yHY6mmB4zaHr9zjH/WWk7uoF1oHLPvLJ06Y7Os4Jw92JNvE58w2KmOfwwp1eW5nQ5M6Wi22D 
 8+fXTfLwLBpJx0WP0mEyW4fNdv9R2FWeF2LaRKlGmHllwckVqkGQyQ7/oPURKyxm7M4bKowLN+7N9y 
 vYezTxQnX790015Gkt7hrRU5knrq7PpjPgqy2XR/T5+fckEhl3W+erP5Vr1/nrKhnh+UV8WRpGM98i 
 Fq7Hp6GNXtHqtd93mzDwPzWs1ypaPbqiea9RaRxaHZLf8Gn5+v+u7edqzeSjkUh7HQDD2nPEy255vN 
 9MP91v9tRztuJpJW4NMvby6qntX2Xp8SfnuTeH0/mMxy1k940TMtKjXq5HlS5+bvG0THWA310jTppf 
 evfhr6WP7pW81vr2wliFNvRYGnvUmOK/k8ks608hugqVM8Mgxn45ie/vSMAYjL6bUaB667/v2rtq6T 
 VUFMeRxsw/lrm/JZ16Ki2HY6/bMntOmldCrd6s2X6y895HF6GZmKOdN/NzZeA4b9oFVrVVIzlzmtjV 
 cP8YT4/yRWjmyw/7z0B4QG5/sLNx5yPqS7v14P9v2Xcb4bmhM7a39xX72+tn0NZycZfzxsQsFQoFN9 
 5gydUefpCETrVOTfdt8/1Zvj+7bYlUUnNX9xy4ILNppgs3HK/m5qRkquSzutj8zHlfLLx3nRy/eD5S 
 2D9va7vltN4qbFy4qUeLvjf3qfLX0UV6DjW/0XPbMOukKzRzDfKHYTn8OfL67wQ5s5VZv4g1MzLlx/ 
 93IJ2cffkM+migmgr1+Vdh2Xl+M1cPhFdhkD4N20WawTU32fXoafBt7LLu0xVOxHUqZ8vA+0L8TH7J 
 dwyBXSFLkaJC2Vtv1XnoJhH3evn15SGZmd8+R4C5oi3/ucnembHUmGp4tEeckOU6my0Xri6tQnVReV 
 5Hq+5294vBzm0GiVqIrzcZr1VyyNDKV9fI+KViFkb25t7Kd1Qt1MHVKfGh3uAvMClOyVi6G7S89Q5K 
 ZPZQKu7BrnI4/2LY1K9du7Y6ertGdi9NvQsnhM77fr72jNtNstj9KiWHDOCtnkpmPQn3fLybTbK7Cv 
 JHFt93H62xPdx7GibfilE8vRonPqas5DlvaWc/BFA2LH2xhmz3Q94fm8HWbKLkPB2/8uO1U0i5yW6G 
 8podqWTzufB/5sd/VbH26pq0SPaQc4n11NwweW4zJloo9uD0FE++LbUuGEvka9gSWweEsNG4MlpzbY 
 171Qh91c/vdMbUvxZSxsb1rxfxb4zrbci7WjuKw7h4XQsPWxlK25FfOZyP96ZwyNTZYvG9nKsXVxm8 
 cPr9suEE0unfzo0DFm/gcDj29RGfeczjfyKOp1i7MjOWSNcjcL8fM8n3n79i3Rkch5p56bdWxHVgbC 
 WCIxS3Aa54nna5F1ii+JO3cuLqc5LYJcSjs3xOb94/jjMqt0y++MGtN9t6svVmS91h8pUHbkhr3k6P 
 g1hYOdjL2Ya3dDdzXds33Wd7QmYWOhVRt9t6c+Kstfye9rEXFl6x5Mn14tT6zBUuEbzS8+YPfnvL1Q 
 +Rni8x2g/fvXV/bUF/tXLW53/v5Gp6WwOqkKofk+3jt/czubZY7V9HdFZvW4ig0sDCeBNve+4KRfWP 
 UMA/ot9ZhwTpCBmdgt48/GO692d19MXv31rDkyftlrDosOY4LjzBgeS9jzyZeXyvp+7K7+OZ/7b152 
 OrS8nJ8N5PVbHfHbssub3Kacln2k0PDd7T41sZga0RTLt+r2555CHLl3UIwVz49YWrSfCvWIqlB0cz 
 bt/7Mq+gWvBaGds3CZkfRm604i++RZshaMx58HaOXqxWLkxQ3DU59mXuD5xh2pJdZLspFGfI1lmv0l 
 l1xGrbG7tPBWOTNUZ1VRtHQfa2TDonMa/hjZ/Knx8n/xbS5NZ3LxWH4szTRVKYZbUSDkKREkVQcFLJ 
 NUmlr99nf53/2npkxzSxrrft3X9dMoPd2d1y3jwzyffPGfG65AuYMpnYxCKVm5oXwbRMxLSyuR2qPk 
 OGxyziIfl9CDbmj2NB8jvi80EvrUxsaqV3+cd+aW2GXMNIms3eynmVnwcGXvTLFQzwrS9/t957IAsd 
 GdL1R2WPuqtgbd4Wsr/FTfdBA3sZX68svcLUnt5QtByl7R8Fq4xvGRR11ZeB4bTLE+SekvrR+zzUir 
 TX9ymUUrTGVOBaYSJAw4UeHPxw+L+IDtKp+zvf9u3/MRp3TO11U5j8ZMvynJO6//fW4eC9D7nEiGno 
 6Hz2Zw+/kPvbV1brXhsZvpINc1jbRG/CcBJQN62alPWDNminGdJKguuu8xpd++ZadwhmtMqNl3Luub 
 pTaT0HYzgoZiddhibT7r77dWnCeQ+4+f3LyKjI36Vrp2DiJlSTwzCbW4H++JK1x7R8+7sWU0NfyS9m 
 pnew1KgfO9IfjnwZQWaLKjlz21k+ViIhdiwyblRBXI4z6hu7LGZS0BLRVee6vu+XfCE/oYTVwGn3sr 
 wQ5tJ0UK5+Ue6RS5MZjdwx9stXErxH/3lcswI244j2kogrWDCOrQFdde2H30ZYjB7Y7B0v9Bi6vIxu 
 mJhRFrioXqaE9G6Vg+7ySNQFqvrmyV2EKfqawWfSovpAJcXMJX9qnqhRelenoumvz8Nx+Zcv1sQB4U 
 5CLiKn138orsYNDa3pXJ3y7LjeGoIi7+9VyoNYHmx38nE3Ghi/jdWC4bvk/bQ6wQ4rc3gFue+59Br0 
 SZ01dyst3Y2LKck+SzjcLHVMbj0ZzdLoi8OUMMM6W/axOFbXWsg7uvk4mxGUNK3vhcIncVoHo/t7LU 
 Zl/5+U93g5QpN3axt3yYh7ZDvY3F2jfeMLXu9Ss1ar0JBDP+3gSLFB9MlHQ5WPRqhsDo/MIkUHTzso 
 N0ZZPX/u06SqTVVz7nr0FPr+024BpO9Huj6DxOfua5YB1RZ6K39ceIH6Ovo/vcSvGOSDM+d1w8ydSj 
 zi6tFBJdMALxuFrZqoRkHziZyV2P5ciAT8f/Y+asPrbn7ZpnVjxC/4vqYyN2fPJnLTsz7NugIhdXsU 
 0bw5H4YHdahV5U39q2rHbAZIGlc7GHwJZIVnLpJfpoYpV5RlpbnE0e4SHLgn7nfSh8IBY9mzF7rpka 
 6tS8mdSb9/PAs0nC7dQ+sx4NY2l96Nb2+S3w0a9QWTSvGFJKS8bdaWoMPfKCx5fP2Ixdpt1+vmIgZl 
 arYilAe1gL5T96aC6bp339Ir004d/2nf7E3/0seMp2I8qDTHXhn8sPMWH55VYGYlNAotnzyfe7AByj 
 J18+Otgsz86cvn3qdyMrj27dam2nTpmdC/Q59y4jlZX2Jnuo1+vFim5CxHXtzJ+DBoPjH0oHJd1FsM 
 3dmRX4t1N5D0wXU1Dqy3azdMQbwxavfJM7RL4c+naR+XNTvLlVlpu0/E7Jq1B7Y1P7yOSGRo+blgzV 
 7mNmMdlNY0+0fsuvMZdcmW40/e1SYiUQb9Zk/5Ft/Z80npw/rZWTcxR2+mepp2NFBLjvNykbxseNdr 
 XxgdH6o4zuV+85bFRpUf1e5VhdubjQbTbd1MiDFg4Fo8C5WHFf6iUr6xk+WKFq4nk3Otvx1nmuHrha 
 fDi6Tne/XyRmqqbbNlR3uPYalBE5pp6PLHy4gd1i8tS69jn1YY8DTsLHWE2Q3jOL9gI4J9c7OyVT3W 
 5Sh69V+++OOmavnDGQAYZa4njFfFrD72ypg+bgpEyjemtOe92m2NlFFRllDswZ4WgaiCh3k/WZDdiM 
 XrcvxmG84rY5YmlvFT71MF2s92q3CLuk37l8zZsYCGv/LaPqmPuWsDj3lTKqAcFQYcG7vL4qO33Zax 
 c7psu+61tecIxXwAOUOcZz92nG2PDwodVxPsK0JSPF6vyWtKPIAa5ASwaRwuZZH/3pY/ZDRPWy1WFm 
 V1oaz8YhsNR513n21tgd4snxwuRpbPOYEW1Z2h8Pq85N17e/0qm/t6J2Rg8OucIUV99d/yCzvNrTv2 
 +gRoC50p2D8HHRUDxeu3P5lBEih+16+OzufaPxmujtdPPc3RZxslYWVmjeJb1PDWRHjB4EORe1HmLN 
 CW+rdape81PfkMc1du/SvDSHqnjdalqVz6CkcKK6vxuFp+Ap4aVWjroy5HldkpZee7vMw1b786dV59 
 98Fq9aemTfX93Sh6E1YqbY3tRxlKZzycIX78SGwLRWZnz6skQZqL5fsKcvdCtPQGc2436m++Y+AkqR 
 gJTadMcVRr10eDdXPlLel3ZaBU6S5MMPVixFvWlWkXqJLqUni3ylOu+3/89sEc68pP7xyyzgN/99Op 
 wy6/z9rG81qzW5cbHbGgF88VIbTKfKlfv6OMwJHwllLdz/DF0n5+1MpmOcIYmO8lwsR6es6aDBBSAK 
 1gtB2+w2H296uir6fV7MVonkrMdjZFIPplyJ+rUL61WXXxOBOv+/F0EHJA6NHPFkPVOZy9D+tPbBfT 
 osFeDw/HJCUn7fE3SeQegf2M0P6XM9ckFoN6oVlrsmwv/Pg4DF2BBMIv5LXF55CoH3pvSQa+yzEPq3 
 /8soYvRd2uJb8IH6WHa6xxHcu9ZCUWevZzmeodBh5/GkvweF6L1mA+9xIqKov61v3ChLvNPrhgVl2m 
 LgwgBAmZ9Wg1cwL461+ljBa49aUyemr25D152QnaFTpnhgiPsU/0E308y3U9PcJsrWp8x51wKc7r6D 
 Fh/t4p6CzYle0Thb++tc/27uo7WUjhahvBzORunEYwM3eYpU8CXB56qPU/rzI7cF3O8BSNTJ7Bd3T8 
 qgz/016uAosREUH80NrhbW7f6VmW7gRT9dijAZKgIEjfN2ng7H96pKr4JXGNufz5Ah+cs1DF6F82CO 
 7Udb51Scd1ZrVk4VpW0urkEL/P5I2e4sz9cLz1ZSAlFLFsJVa4HTvJXlujB/EQPh6uZGuf/AgxCaTB 
 NFTB9CwDIU5UExdrAn0RTW3fDzEVkFO0PjPzcAw3h1+u5b7DdQ7fZOYdal/embi80dgAOtUh5e7BI3 
 3Q7ZPaNa/TdNP5cAUIJrxak0NXqrvbHcR+Hrxc90tXlF0d46OvsrnpvvWFnoF87aGfqPXzpzw6wJJU 
 OCz5guRDani7To0mjeRMaKHFDG1Oy5fbutY61QmKPbahr2WsmXXjy18LVUPXYp3JaSfAQU5Web6Qxc 
 WXmE3w2bp3uPWWldn3S1qasN/48JScCV31i0BoJp2flvFgMmCQ44I3FmZbO59Oh9yz/OLHD6SNJ/Cz 
 4NvnqfAQkZVAt+KHy7qr9NpBtGa/TXX7rSgNm09Edyg+hGQ6Wusm7ZlThbmIlegPizqLXtSgZM8P5Y 
 07dFbRGp0wliIYIOj/zRxWUt8ZyzHHUNQ5Bu7P+GsMm5HTHxv5ATzCbI5fe7K+wrY8/hrOzVnjysdG 
 bc+76Fv8aty2cb7c9L9Q2/Vo/J1f0k1znk9J/VKvv9XhP04svUKuJ5evlkrOEXFjv/bX5WDV6CEyd8 
 /ar+XlnqwQrpk9Sd423KSzXU4B9FNIxOJ3k24fkumbfXl6Luev+0d9OocinDP4Z1i305VqbXfWOxPo 
 3Wr2Z1mx/95/1hT43D8wgrEhlTx4YzNPAmwICgc1oMxs80LXLpkvLbdnPCHGNhdqvj6D79GsDMlXtm 
 T3A3EyIDj9fjgfmHaMAr3wSR3Y/bJeFo/PLBaVo/KWcLLP1PEmh49l3O/MT8650NyLvIn7VNCu13Ms 
 ri5faWYocmuBH9OqcBXWyAORFF2qn4qL5TSH88lZ0W/SmO6FtrUlEEJseL5fD54DYxuCKTPRB8xO0O 
 ehzil9l2er31kKtupgMW8iiLx6TwYkf3EByabjkdJl8NBg+qLRYRRKqPr+NbPn8Go+2BMOjFxovijb 
 CmCEIjE/Z/Wcs+Wps3KDktZQwwyq/xB/tvKzRZV3/rARzkaGCvCsybbblUT7GwYtgNy168NWEjftRI 
 qCx56i3HRNr5OLCEfcCh3dN1aZPCnNqouoolbF3Hrt87C305a6zhwQyMGa9qBee4a3JF2WdPC+p9o9 
 uFINtFIy7F3EtbKuDqxBU+5y8aDmH6X3ZsjbKl7WRwKQn4fi9l5fyYbaezi87pe8ZzVtxnshaxekvO 
 j+4j9yuMTiufPziMucfQ3g77Fjg4w33LO08jAGoURAFYkjiUegfpGb12tpphyK5vPaTx1odDj0oExs 
 WLDDHSXX/VmjaSf3N4neqQAxL7gaGGJezfI7PBueZL1r8AKfxWcZR0rxcCRs1fLbUrfS3B/QqN7fI6 
 OJN5bHn5gab1PcpaQTPxhKOoLyjaTfSpFH7iSivKNcV3t/83eo+yG8NDX+wNWoXygtlfKgRwQxBY7B 
 PxYnoXawhmCjUyskXl0Owcy+83p7UMyX5vXf7ysQoUSeYBbiBE9TmWIGREmnJV6KhKs5JFdpYId3d4 
 kQxXZ/fxdp5htxXS+n5N2DrfaOoHvFGPw523XxUd3XhRStPrp2ND71p2Z4+C3vpNezJRVDaNYLVv93 
 DHpq8t4k+6nPXcywLb393HHioBcMfF+7D/UnljTcYPHher28aRWvD1tHrzY9i2HHQHulasNtthMKoz 
 m96ua9tYu3VB0EBCj5sPhS3L5K2Y5Y3mcQRnou2cndJ5kiFuyv/nhyZ+TwBaoiKnuGiVwQnZLfdpkH 
 2vam9fa52Gnv1k8oh7t1r+Zq7kDgJIeXmFakcLTY5l6Onk8Vj/ESLxfoaa638cOCEPy2y6WXl7eT1+ 
 WLZLO/RuDiN0wx6vnW2qc+VmwSP1VfRY6HuTVoWwQVIgP6aGb1Ro+AFAJHef7BtSPVUGae/NxOMti9 
 4NWDo6V1R9hOnFj4bTDyEMNgNZBmaFa0TEEjv4gx3ez8Ij3sPHj+N/J9M30JMfcbsJ6ojmv3ZG3XoJ 
 YzI3pxh53Uxy4Zxnx4Ns/WmMlqLtWTZ2CsrD6tdTdEMPcTTQfIoDpjeXVjvHCMJ1WWijYIgrdkLCsk 
 4c+Lgo3xc9BVIfiUucziIMhePt625e2/Ggj+d09eWRATSsLvWDu9Oz+4nRu5MW4m8udmVzbDxuzFYD 
 +iep7PJJG7NWNzmz6YW9mqEQqTfLYdE3Y5NmkA1RB+SS0M/Uq8Mjunu9Hvd/Dc+kF/z3TacdDcv79d 
 dnlYe/bkfb4BuoV/brQ5Gxgs77yUt1CHOEgj8trySjqoO1mX38li2QmnRi3u1daUKVkA06LzEdnPuv 
 CoKcm/caaCNaz9DjxeY81faU27mvj+d7eZbM0692kgn9UOtN+5gMyXT33bVfm3KQ621r9wy7MD1Nqv 
 RMq1EdXA9n3Wqp03snsZMtXmogUfMOOWTpVgFyJ7+mE54M/7yPCg0Qo/exMhnvMWEKx0H9ePNuV3mx 
 22uLgCwkdQvZVO5YuaU/GUCN0EVFqEaCooHI9+qrNYph7r6gREQSu2Z/cF028LtQnbzDyCI+XcVsad 
 3gfBL+JwvRgF6fnJOfCnsz7wFhHi+T70jwxzM7WtZJwbEPFq1nvOJbTezrCMQsgZmE4Lxca3SvRSC7 
 Rw58RDU2lXytE4+C9vss9oD3Ic2jNUGV86e7dlfHYmChOisXTSa+6OkdmRfMjXYXN9ju4FWp/XeTf9 
 8U4ZaKe2C1FqB4US0vwzGUPzGGn+JDPHFY//6q3fyAVOLqcf0xjNLn/3U98poN21mXVx+pPnXsrtst 
 hx8g8ndSR6jtLOaP0bb/H2Anxo/XesHT1GOpa3pWlOY94XKruFg8KAUe0Hy4yl2lLRnn4KuAse/zM4 
 Zf77Q1RxwH3EsOyCxevPWvPkz7CIVZjhZjC6LqH/Lu9MRVm3NOzFrMREFhx3z30tnw+Vd3Teh6l1C1 
 3RWfpYq/q5NUYpooVdzBbNTw60gY7N5fOnjettf6YXmjknporT/9mcTVjb95WaTP2r8N80O6d6wQZ2 
 NFXK4bm5hbBlQFEaoQXY0vmmDJLvDRLp+FISYHD4o3JkWq2ENKFzg9vn2Op/pm96cx2EhPxy8il4Gx 
 rht3iWYor62VIdFZtT3L2nxHj+rK4+EhG+Rk6dOs9wCo9w0j7BIpJkYxStxem1C+9/kaA0X2wMLnor 
 922JfisMiVWB4d+OR0qiY+7ddv++G8BMPV5+PascBeT9LSRfyoK22KGtfh17GD/FQnyMmMkelejPoV 
 OItaiaP6kI8echpuDlLPjM+TEwMtNHLza/ApZYgtfwk99Ko35SBqIZDz/rFHZ+OD+/DrN3q63mgxGR 
 fg6+L6D2HXtrrt4/6waFuTIHd/fpqf1cnA+830BvDbYjZoV3W1FoYLOD+nbnJhkakijCGN7p2Sc5ma 
 5484fFzCB1MEvkYZ0/rtdrc6PrKgQdFbt29PGyu/jL3czpPanL4JUKHAofbZTemgHypQHOzGIU025d 
 +6GCVf6Esdi9/K6ev1kH9O+IW85IXzRdNgfuT1DL35tSlzl+ZHbXO4HVnkarvGkxL3ceeUmn/HHN2F 
 E7RMmdbRAFtKrfcW3iLkKvoxQv3htBGwW5N77G11fF12k0HhJts+iNlQ4yq3XBxHxXhT9w/1Ss3GL3 
 8yorRSSSQXtJp5o7ew2YXpYT7fZgT0GbDc2fm/uUG9vqQW6ORZTrUT6ouLGJ5fCLZiq/LUhTjUVP8e 
 84DTRs95vA+Zzl4zUwrAL1rMN6065w89ZG5bSnh8FNZySsvAlzbYDvjxgtjHhxvp1Mvbe4P6Yk5wHQ 
 4zT6ncqD3lRtLRbqT9W7NdF0VSuQAh/VHx1TXSIh0I3eeLhZJ4R17vepkMLwUyE9/dNRqAS/ic48bQ 
 9h8MRnt6tUXvTcZ4SXSO0eANBTf0J3WuvY+VPbL4RI/jG4k//XT6a3izI1EHnJDvdry9G9tt8qw+kH 
 Mr03z7hXPAC+Z9DLHvTCkRpPRdVvMKYEb9g1ps+2MDsy9tPYbkEWn7ovzVQ3uA9fvdbOHInl3C/8CH 
 UztlbV8zinWWGHT+mnkXHfJfItU1vB4s0wGn6q2kNa0nYSPwYIitKEtTTdlkGKP9rHB7+sldAri6qN 
 fExX55Aq7LpjvxE7NbRb9cRm2FXitQOP7PRHkY1WcVq/C9snVjbOKav6N2+hfw3CxzxES5s8eZN6yA 
 VibGxEqBL1ldLV++c2Jjll6OK+07LbzrCyvufmpCSHpfNLwKXxD4b50tgtz/Ey7fiYbnN79wiGx0CF 
 85X6oTfmzvVVlB4omvkyDF73x/Odfkfyl2pujROXXwCoh3Hqfq+9f6ynzNPqi591yrIvFa9u1VTfaA 
 dfiA+e0sxjw3GlQeUP9duq0p10uePHLzQ8uRqNzWp6lzWS3bJTmZWAeu0Rc/R3YY/Iyx3drO0XD3X4 
 XV/tzedCXNNFa9KGPFtbJ5Zn3PXfwRV0rMOesh2PXSwfZiXB8NhXAZOvLZbnLAhoGOa0q+5W/fW7pX 
 WXrE7N6Ww3lnhMTqFZr1Z7bqSaYg1lp8LkwLr7ZN31RzsrlWiQ+v82q0lnNGKA+wwBr7cKn8pSj+WC 
 xPjvzLSB2BMdBpA7aG0pyv4P0PnfFT46TZThzqosZk0W9GdC76OJyxqZ648gf5GWj3fo2ndpPmn+PM 
 Bl/vQMAVruX6GlDHeD+3qEQFFXqJj/2KuiU4JbavjnYV73hwc5UeHSyULA/VefVQZ8dni3/8/Q49Vp 
 dJ+vbD3+hefNEGlHdlenXophI8p2J79dzYw18pRvhnb5rVtmgPVzeEc9nFQnIcbEcXYyM4hlrOIbB6 
 l3lNNGvJ428VNNitQy+25Zrtnpy/S1CFXytOu2sPxdHje3P4WdT3a9cBxFSHy/H3xp/CqTGbJBPg93 
 A3UPVsnapTvFagLRcyQjX0WfDXFzUXNdLT4d3cCscEnm3vu1+MWT69bhiMaj3FSu8reHK+15eFvalA 
 2eXj6i/rptb1Mge4IQG/rY0R941TwnpSRX5Wef1eWsOUDEh0XO/ZZ7fwFADpuO6tT0vMbuumijTuL7 
 iuBHHO6x4BOTWY2/l9mRrzzpUcN/2YXLYt3gOEZXG19KLdXrpSyZ9+nU2con/FtPBfHBonVt6rQ/kv 
 0N67d0jQopG61F32W0UYX4C8UNLa4ZacuVCY7uzgzqKEJlEfauyYqrMF3zseWlyujS+8NQEzL4IyaL 
 8+iRokj3R8YLYY0HNjohHi9uNBH9Gxpg9v5+G48OpyiQtZ/BI2YL967HMdM7qpAAGlJk3ug3KUmvue 
 D2pb2KdHVicaMgbUWw4BvlqTb7N7DTanJoHGdw0+Oqg4p6DDbuJp7tZhxoXydpr1q2m7RLLrYeCndP 
 H4xklRaT8kBvFrMrVBnl+9x7EZkXU+63vCcbZyt3XXqPL2Xs1EBLoXmqLrHXvgkV3/lTa1xps4H61c 
 5TMDDn/uvjQDxqcVMrxan89ay5Vme2WzApbdqH3weAsRpzCVXrTMM666luuc/p6x/pvPNPj0+LKK4x 
 ZiPx0vN391r830ap6RGuzMOHn/NPFE5FxfkRP21tKVfJHOg7Nb8MpCW6woWkJZ+kPnDrWfFGlomaYb 
 JgSZWbpvlaCh2cR9GWdmWDjvjgjlzv2x5n16Tr49SDSl1J53dVnspWcOhpA+TuFq7pn/DrVhfa7Vk7 
 QsrGb68rKAIgh4qmFXQYFSAvH42NaP+8+j+NPm0f86XhY9dvJZ2DLl0Rp1Vx/BLvtJxhGnUgBL5dV0 
 qo2h5TANETp2dCGR0bvHUJBOQqPgQGq1/lSHwwXBaN299TEObaDnXFUf0sktmDjVIUqJ5Ipd+qQvu2 
 tCl0ZTbHUbHR7QW3iuyO9ER1n59GqLa982jaN0RAWuDL4nvjpxK3cBcAkF1sb/iAarvRD4gFyTZVo8 
 jvuvWbdlvqeXa88nS4/Rh3n2OBt9hvWRhXFy1fNq1vucceeg5CibndXR2oLEn3g4yvhTOnJ8nZ/LOY 
 blNvizdZqubLa6Wqaor4xjqVVtW+xNyFZNq+Z0S6936jRauw78rRW3+t2Qg4Ws1+AIovGn3qfK6saO 
 /sbWPlPH7wj9nlFrbjF90dSS7n9RuOZap1NXBmsnT37ffJ/mGedq5VLArKuVK9z1bOiBf2FTh7UNvs 
 TRxVAne0O8FVy0Esxwh/ygfMc3Z0sp1hzKmZEBfrM8Dcwo+WyPuyPNxwQOtMXvzcW2Og402mz+GBC8 
 l3lJzt9ADsBPSUzcTfuiosi27Q7xp6MAmie25XEmPdieq0QBD2I1HFaOH3Hh+DpZVdyzKjdLpiZ1RM 
 d+ncteqYeXBodKRmd8Lh5XvWTw3cJBq3zlHVj5EvHJRDRI1fTL/um+i0Wp5nAjm9D0Ws+oCYPuvc39 
 pgPV2/v/WWSC7n/3XPSMqrWAbOcQInw9X2/Plybgyu1gRre+zype/fjBKCnRrN5KzS7OxlvZ7LZr2O 
 TvNch6V8slOrCO/CfR1d3AwKtAAvbWyZXTV7Yg9a3Fwa/wTugg/W0RjePGsa+sFl+a1ZzppdNqS+1P 
 u0unFnxf3L3MB+lYMZxv5vZWEzmt2Awnwanu42b9WatQEXNEBsL2EfuOoqhs3bxbcyi594CUTu8Tma 
 35RyrI0ne59bOT8ZXnkQCIDNWvPZ4xBLmvp5znIeaHXyxYuX5Xysfl9jeEL3pgiTymp8+i2S4mK1bE 
 iG9HP7cXc9qA+Pu9ZS+/IH76SIPnnP7Ap8GgwvfTB9/a1wnJ9dxiPlWSIpYQid/i+9sgvOauHOzm5v 
 9NIE5wpRltaqiaav1ixFFbcB7r/aWYy5VmQzOudDrnW7H5r3V+wBcM7vBU9xa1qlXmwLHyaNe8D2yS 
 wybAHpu8C3x8PNaRm9+jiYjj3xVb26rr/FkOskTOj9IwU2vE+P3rjK0+nJzN3oOZuSaOJ7aq2PcDm9 
 dbK2tp11rn7eu+PSPjziUGGzQo9eG3/gT4czL6XSK6D74ZM96ERbiDQxp5Do78+pjUBEdpdNpr/Tjf 
 OoXExwWPKMhbicfedOLdjNpMLrHndyEa0RAsgNvegKv23zmpo4LO4wPS5NZj10PyGUfYaDd3giH4G/ 
 A+/ir+hKqw0JuGeF46plh56XPvem9howIa3nfKCN+zrsmPCq4Vuco7hdyR90NJoH2MRre3qCbB28pg 
 a8T4Qv8x6vy2ANujQdZjcVmLaakTgdWT9xBRX16Or+5vpGFu6R+vr09qePCToQH3S0uh2N6aVGblGk 
 sp63aaD5cHrrLFR+8zMqzyAZcmZC8dtit2z26tuKzNQ3OvXZFOhgPd8xfydF7H5jDsfHyYwv8a/uRc 
 e0N0wmDYECsTsA+3hZVWNN2y/tXZzeb4twO48qKcI1W96AO3LbpfJpToFfjLxNEwILJpQkddZuMvPa 
 pvSVdkJ+pa5Mv0+pQqf9mUOPX1yrGDL4vn6/LTLucncNyXzkc96iBye4I++KpEHgtfVVKRbT0qRnIz 
 VK1U33P6aM0hPyuAy7nf7LSZFeHDYyWMGNspqf1A9/rW9QIqwJi2Gq/rdmHF1pneip4efRJa94BRCN 
 AVy1uwecdO5KP9zjaBCBwdxtCZPYfTYScbBivYojMYteeewOtW1sP89iiz2dSkFc56EcN391upHmOr 
 uyEttf1kDs14HWokL0GsxySkPWTQV88HB9XErzM968KOdmCN7InfEFWrzSDle++ouecnVoTMepngDG 
 tg77gVHUMVfLFoXZ/4aFKoJ5awW0pgBsCTRLpAEPEgfZJ6QNgbttRRA2aj2x7j/JKGaHhAJUm4jGpJ 
 odWxSfB2ev6Ej+AqC1wqynVyRDirCfilpvjZSFDgVgMB94++57e/rAx7mNXtrsDOssJoQgiUrPocYj 
 v7rN5xlSpxco+QgPHPO6WyYL7zgbDbl8ISebAiOJdEhhM3DPhBlqONWlhmouG3UbKiXTcafUKYrnCr 
 9JaBgvJvLSuV6pnKhqlmEWKaTdq/JweT+QVvdHJX6aDQ2aZ7Q4PXuhN19C7/dYI5iVPz2c/Zxzs042 
 HGvmt1p6cd3AXgbfQG2y7TLDrAPq84rlm55g9yT/fPdnjIWe2bWoqtXNuQCP3ZbVNH0QeuLSjoVFDd 
 3tJO98H2OdVHtvJt9NbCMciuB6uugkE42hOK3Rr3PoWrVU0Y6tAJI6Hd6BbWqV3f13f46q/HHYWG2h 
 6tjzn3OEnHHT57VcfN1lTfzYbxu2suNP3PRNtIi4vAaAYC6T/2raPXzTz4V2K7o7f1fTz4W/qr3JM3 
 42X9NYeyOb2h7MgXVmHHXdJyFVEiRrm08wocTea/+Dn8ik/5hL9YA6AsZSdi1u/s+6YmCzkfqR4aiY 
 2eFR/tRbnpPUSMWct1vDzp9uFjR0wGbVmJ3sQrJRHS3mwkXg5gOIdtLziemcviDr8GUN8aSFFpTecN 
 rr8yVV5pfpnaW87E7NvMUcjpym65KniC9Nbdy/H0HGFOkpy7rmDzrzCNvv4PbAWmTlZjgbJVQ93jfJ 
 Y/w7kC10jPstuHaTx6fyN3XjwMXwKU3j8na45FO8Aw9XD0jC311+Z/Z1li/f7zrcuQ+p1HDTzoldQs 
 7ZOjkVKTt5Dfvh8+5a4cu/M69nYgNUeDYYYVwLu4iLY/cVgFZXQ8J7KSCxYjGJT8zv6mlbN/PAHsbP 
 yVFm8S+189AhxvG+NZpQ73MCmq7QOh5RCOrVzCOyABw+zv/loxV2hxrVMzmnb4b6jFMr5liZk85l/g 
 KLzdHcpDcatXm60/lrZf8eQbWpMOsSt2/Q4711doOyoxcpvbuoQwlXIZKm4mLVwkLZIzQ1wuN1E+S6 
 uQQ3NbHwiunV8r2lt2Lwmz54V1xz4/XghvpfUmPB2AS8VepuRwLofrumt3xlYDjdR8lnYJb/gIMxa0 
 kn14Wr2uzrHGDtDvndZxg36o9eAmQJtVaj5rl6z+O0LwH2xEZhtFIFQDuHU+nvd7+IJ2OVQcygZ17Z 
 49GN4jBcwaoGV8MHL2OaQt31x3vqawlc8QlLj1Nqey3SCIF16I+7Hvd25ePaVkWwBEbiLEbne/sFpa 
 U4nkmaStclQr5QVB6enobZyYPNyBaX+idIgO/aewOvG+NdW90/hkXZe6C0o/2HXgQ7CXo+Iw85pTk+ 
 2XF1aQDSVbXZZns8vF7//srN5FbnPj2ltIpE21BpApy41WV8vyOBRlFsac1oVQXVKAZLnmwWlbVc9f 
 kHF0NCI3gQndRK+E8piKYSdjV8Kv+0+ul4UYHTAlcQqEbkZDdtqlf1ilX73EPNGufFb7OfgbY5QTyr 
 uEqDXSScHYjD3d9LITJCnKy/kJ2ZULuNl/1UuK8OvZoPSddRoCPqVPFZa/f30u48eU2hOqBj8brfVr 
 GTn63O46QFrjthdzubAfUPWxp52Rf/lUtdWvo3hZ71do3vhjKUaXH3PAlG/eZyt9hxv8ES03U/X7/3 
 1qIzYUfnyA6o0iVDPwrm113fQpKmTYeUPMFZtm3j4359Xo+TiCufftruYTub1FK6eNcEikMx7enjCp 
 ofaGDyCN2qHEC5bwUlYpyeuWzJG2cck7DXg7lnD16oHZgptqUjeaM9afM8GQ3Jh1dgzu5+PRds8Vl1 
 +8hVeXDC40vST/v6Q0h3OVvdeLAJm79bYeelR6qRBCWLUWfGFvaa1nw+ttby9cAaKD39fUvxl6+FPl 
 6n2j58haF4qyLOoFG+8DJVjg6x90WgNBBh03DG9awGkgFjwbpSIRTCS0mIpjLIZgRVZXRr+YTIwssI 
 IPgLN+yv05BG6PdqHd+f5vC1l/6CuviCJVN0D3cvdCx0DJjPo2NWJgaPzeeUpX3r52nvKfePR5yrHE 
 1dppMEv6e5ZFiIZQvmxX1nua2o/vFapeH/P88lvPq0II0/1678+NJu617UyCyOxBLjbrTsopHv87P1 
 mz3DkpcSlNWl9/wQORmhJaU4+xhz9jMXG1hslwpHsLY9d4vG46jA2etCDMAqxg0KWfdZsUdcJi+jdb 
 dYSFve4qN2bxklEDh4GluDQibN5tNasCsRyzLLM0Cf2SoI60u42IKEB0d7D4cUe0cHDdz3FeWJBzcJ 
 yKLzC0WQ6XDQ8u6OLl3b4jOGb3Zt8nzddApDSVN2HZPsM8ZIfNI28G7/deMGAf3MD/XO4wB31d93Zj 
 Zz4s+O9c99JesP8zB5FAeUGqgy1tTvSsL2E+ke8tzZf5CXPO6AaDQpmPgpg6NTbKJq4GwijF+U+Ujc 
 5j7fm+3KNoJAFaQU906P+lo2CXvBSXuOt0nR4bNSnxvl6HEyOBnH0z4sqc58ZqO6VmbJ9bJVUy84Tf 
 bPIkEGNV0K0rG15aY1LEFYolNvkLRDpZFwnN3q4jAD//mg0PgNaph/Eaz4beIo0Zrt5szSQvpjItq+ 
 HB5eKb11zFfz8rsXTCb4ahnVur3Ojx1536uiu9hBRWQNaj+GiNlRmRbYUhEF6OzSdKB2I2ajdeK537 
 3o1dSBIbVG9/m5ZghKyu1EMu/rhMpY2vr2L1OmPLek6nHzbTufVeaqf7U2csFvqz+NxLvav3nW0gt4 
 xcnrhHxiz97FT7O8TkfrN5Azjp4SzTxu9Vf+KbtiR/PpM5SkyBbSTt3L9pt87MvmtGJMWg0yHUqCuP 
 2aX48zXEI8A0d9Ve+ONph7kyv19f1csZuU1Db12aJz+/Ofbtj9q4zwWzjxNAa7KVQT0eFlTU30903r 
 1MCNheOlf8utuj636fUc9p+t09kBb2GCwR1dRX2FrLeeovtPvfd1NN4PIwBjLPc+tjiCEv6GFtCoDz 
 P6tbn/cP3x2/WHHuadroIHZm8GHQ8xn8nw+wM1ndhz7/AzV1Q1VAMWLjt9T9kX6Fe3xnT36o/pFhC/ 
 rX5CGPW0LmMDVjvVOTaop9c/UW5dNrlo4M28vHbRIlVfXzU7trvTVGDjvjY+orLLCp42i+SeVc+xhV 
 ifQXk1w4119XI7n/SrLrtx0iO4dYt3F3xO/tliYvgJXFiZ0Ut/Be3pLoSRr2Ij22DAU6qCCsB1kcVO 
 X59yYH7l7hrvqDx4rp+yMxq5cSzlT6maQ0Mm3yRSg2yU3TL3CtZzmyT7k8v5ZRezEgJwL8jxo39BRJ 
 9b+/MTspIlGdAC60izS6nRkrsB4Xvs+/ROzsD0iWAjYku4iR3yUsMFxKgIivIE2TltVZd8ytjb1XPm 
 bQNwx+ufk1H0bkhmKOPJNqBcPqgy44qHyb8obnxt4i64oMfv7dUvCREbjXo92UVKX6mpfsc3fsP8jH 
 k93+ZqRK409j4HegwpIX2V3nSg4dDNHfe+jZCNQfhG3ujsB+wZ7bgfFLqBXue0dyynDsFAIoTOyMhm 
 tXp2ro+OjQXyrwHHYhzH2+5Kumnq544f21DSV3Bft9SSlXkDSMW7TLNC2/cBqzmV40xfaMgR2kMZui 
 aQb2p4sKWn+QNwcOcZMVbSG7VWZ8a8PmfjOn2faF3JJ3Ffd3fMS/rFW/oue5QyrXkFZDWqCQ5jCvv7 
 tqnQxoufgfblfax2Zm7FfJ7aAPk/pNje2OtvnaVWWcXetLZXi+Lnuic0RHoMJ0yv6Fnc8DWPYbMvBP 
 ewvlW848cmEsfKs4WxTJ22lGWHe9gezCIvRb8QC1X1LwI/oU0X8u5NfgFXi9+VWkICRU7bE9Hu+7qP 
 psc+FbD8d2Cpu1v1n0B2Hhsq9ls1hUkO3ozzgnkm99tXvYxtK/Tdv4E//9p72lzIJNEedysKab9X2f 
 uy+78BNxoK82uii9dZzrcmYVdwPFIHsBXiOnVmpVh02igxdFoMDIWDw67SKD9fW1Uz4upiTLl6uWsy 
 SBBYLXJGhbdqTUy5nvwCzbr8S/aL2T285n1j1bmXi8B1nVAN3t15w6SAH7fQn7ejhGDe54Q1qj1f7i 
 fPq7gZTsKJhQyZsdrt1jliTVen8d3J5mxv3tjZILEflKqiQ+8NuxrdPl+HViwD8uel4deaETqNGi51 
 YBthGXR3qe70hrcwWp23LNsbf2KnywwotVDv4mPFqaDx+aIfXVIOWmJB9/8aRmixfRX9men1ztW54g 
 cJ7kfr3QC9RnGzn7lvZYFVwncke0zvEoMsWN3iy25zBVuUBm0b8roVbF+ew6vuawmBX46vD7/c96Zb 
 HAN02GwB3lV6qsoz+cDZMZy9Au7meuq5u76/+pcF33SkPvaln79RndX83kFWrcCqfdBQLfqY7u9dI+ 
 KxItXidwCmv/bBYp88VoB2qGk1cyPtf/bHzrH2gqqaTDP94I3pzq41WIfKz8IZrLFe4i/gBhpzFT07 
 I3LHgU/iUlxfo07dYwZZeouFLwOX4fRYfdGO8s5qshfXasF4dCtly3jkwbbuUVxNwcq4cO0/ElcDjN 
 ZMVgSao4W/R8WU75vY19CmEaylfxl5n21O/x9PkOyGcsFKU/3v1VBWr/XAk7Kv233ye0JrtkZsL+RS 
 P9Nm604t3vuvK7jYYPmBYvB545TKlwta5HrPme872r/255KUtKD35FrWRMU/fz0uqaSl1UWCTFjUHq 
 /jyQGeyF4mVrUTgyvbCjHmby0qc8V5fjGoef2sy0Ej6WV/MVt3xaCjkFZQ8xSP+oNmZosrbsvKors4 
 5IsS3I739SuPpdVcBpOMZHvIUlV0WhP7pfu4zUO8lU+GNvhpD8Jr4LZN8Zr5QkbWAFYKMSfNV860It 
 Vu3wWKJzgsizo7HM0+l9pdvZrQGzOIhHdGduzihppvNgt9pf235c+xSkYKE4drbP9HcD0sc86b/Lis 
 wzzcXi7jREAIgVDXvWX0lbCxaw1frqT927SN8VFyI0eQxKXPS3moSFGVX8QmwG7Tr5wVjXN7uoSFhj 
 cmOUvnbhxtl2rOkCVtxVlduXNVwE1/RFLeWa8t5LXrUtL8hzZ/jx7qCY00JF+ytXVZ+Uo/X+EYjjUy 
 V00XVaUeblK0jrw1Ygx6sW9ZWY+/u4EJXd6WF+YKiEL/Fny02vs1uO9pcvw4NO0YLQ+svWH1WaAU/Z 
 D5EsTSE2VibOs8j/MeML+m1xFS+tmeeRjZof3PeqZn9xq0VSYtc4S3UD9nx4CEGXl9rN4aDJZ7DmUC 
 wHfeHNUbWFALauSebr6IiCMG4b+LrymK/gSjOsh0JBdTNJam1PGP7KNubdj0NpXRFe3V2fs0/lKZCX 
 CMQa+pjCWhbGCw767ZfGg8Lfiz1ALjUkwKaLgQtw1HMQ40ad+q2jSTBdbMOT+G1h9yBo7Zb7DbvekV 
 L7Ipa0hHxGQPaGX1Yu3tGyMfmvrVGicNGb5bPAPthT3xgbfzrHZoteqsq0cJ3m+9NxIepf+5HFHSFX 
 5MbWjG2pxE5OQdvDts69e9zIVbXQzeR2CawA+7mwsSq7CJxLvlB5dF6xctD7/IU9skhK9jqpDO4KLX 
 Ny3zumtuPXAatzdgCH4cJo+Lv+uPNkgex2Z8Nr7DmYEloTbG6tuzhA/YvPM8Tp+R1kxvj/MnZA1F1V 
 wcdoXF/3LW0z51y4nkUWbfph12w9h7yPOyfVV77YCK/+pMIeF10gG8NH19TqCeoH6LHLEqsYi3Qq7R 
 m71+V347rN7M/OzWl+xCJGlRSy6udmhsp6ObmVKFJ2lJdt7O4o4fvbvOSNw/PqqIFkq2HvfpFD6W/7 
 BuXkvxiaLz0myybZ0W3MW1CUmW6Bd7J7Wwr1DixvmiAfJ89XEE60CxMkIkoQt9pS9brULd6RLNxMjR 
 GDafZrRPDLWOm9qYUtj7UKfkKeN3yi6gT0ci96QX8DlJ2jzYwrumjWBonrU5C3Ah5WzCBj5djApxIU 
 1KHrXmK1ZrlWBtI7lLFtubhUu0VlFum6CbS2JUtH5fIPU223/a6FOHFJGeN0X0k4gguNrjDEIdE6tS 
 kDHPv7LpaX5Gu2XngE3id0vns+bqZcbV+TlfbVRl0FJp97ZibZcnkWjUHIg4NVyk8zfIv1doTmVqfp 
 IrFkXXWLLY94A5FCr3VAttfqkseu82RWK48uy5A73eBlYaNTw+mnEc6TC7tyUxj40+tX9xOwILekm2 
 7+eAbR55Yf5CLspvR5D4O8XJ/LBR9wXRv7A7cdrGsLRyq5uC96iMcJh07SVf/wa/lhrLuIBTn31f1l 
 d3upi7Ji87d9T81aFhFcIR8NYB8/uObzDflIJofIZJ6GsIpFhAqdYd+ycTyy4bX0mSvXolje2pDcz6 
 fZhOmIEpsO2usgHrzOwHw07JY7d37aJLhuyk8iJTDtIq0teUjyICLhE25289Ha88BPjGq0GgwKZEiG 
 7Ho0+xmGfSRxpX9OdmVPqN7MAccusY8ElbFZDC32mlio9BnmHHD+Qhsxar2dZpDcpMyTzcM58yoAu3 
 3ZlGd7BczEZuSX1oxSOWdZafX4tivjBvy83zbdhCiyLDTvNKFNy3XA6ATrH6pyULfYIMnqDIS2mnnF 
 J6+xIkzEo6/HZpV5JfdXTsp1rF5gTD48OFaJN1dpeK0nd9b1VurFcEx0l1pw0//mXc5Iso7c0EQXUv 
 rvB9WLcgBfH4ZS9i4vrsDzet7fZ/8i+uB6xq15eSDUK22i+RAul6d8ULNGFDCMJk32fdc6jDtwa2z6 
 UTQkHUj/DXI2bsCM7tvOtDS3wC0jliwrHTbka7V9uhZjKV6Q92OygVkzA9TqUfqRzBaN+5vrDG7Z5f 
 Jq1+DmL9xwE+mc6izWnz4K7qkpp8AeR0UcfX6Oa5kwo0O+N0XA6O95KtGv9v8Ud1nfF5I5jKxavtOk 
 ZDqGqoRXdHxrOtrAEbjZu0JaMLoGSePuMbjnK2/ijMKmsnbcBHZP8D+IA66526QpafXbJsCl0tJ7eJ 
 FGT4bHyBUXrEIjCaV2v6iHVJ0arcWIvzZuupuWW2KdKtoFgKNqg9onwqN9WdKWYfykr5RrPKreclt4 
 zoCMT53GMG/VmrQzwpXzUm3kXWhaILVDJ+1jyUnEj9f57Izz6VKuG3x9oaMLRhetMZs/LXalfU2aPd 
 /kyH3h2PZYQT3nnL/HQZ9zU16Fc2pnpCyvDq3T8EOwAHxY++4uow2m8vIIz2v3I6BGCcso9e5BQ92d 
 nPavw/fqRhFliGbMB/O1sijSlJHQq5XZrGlb2euMbuV8Gu/+VJ11qOu3RwrFm8EwRvE7wgqZ54Zk2H 
 DO/xH25nsLMila/RaiGIEYoKiNBERsQOksxcGIAiIDXYgrXrt5/tP1aCSOtMzcWYwwPus9cS9gb4wH 
 ZiWyfdjRMu7ITlTubUdL0zl3WikzSGD68x8+kfy0XuvrKvW4nMvjHzDWYLT5j6o5a32zgSmx9h3OQw 
 t1l4aVOHpl/X+2KAZKZAL5cc3pT10ptJrd0u1pM0TgNHn6EXHg3tknQX+wAzn7/J1B4VqSrSIFN9C6 
 LLWq7RnOwVLWVUfh2myatFgR175O1fcwn41mHBXpwrLsdVwAAgr5zdub/PPOx/Pb93ZltuPQ03fyKg 
 rrATfvRn209jWd1ZfQLpgxnZtv34edgiA3NtgT+i3oS/Q6wzxnuT4TZptjtzeSzw2JwQ+LjcD/m2Ck 
 wOBflBnvWnXf53DJeMsMD9+9cB1GK4j9zvX03vl3Z7i1onOV3R7Tj5sX98JF8Sq737D6Z6C0XlPO56 
 T+meRpfdKGmKMRJ9j6RwrgWbPz+0522ep7Hvz7uSP3pdGDM0PDBd2Ld5CyTzuKXS1Ip1L5ctylhp5N 
 retAliz00s+gTbqe9AASRvVmlEZSvMh7PevXSEZHC0bOzMGtySZa/vmec65f0lcw+TX/rOBaLShOF2 
 3+avuMrjRJvfBlUQ4lDi0T5/TnjeodThsDS+VpXm6btv8kCn54db7wk7Q+d7YdDnnBTt0358PcGU73 
 3w4s8FXu9vhHgv4soU/g93kuUdY7rjE2LlaUonUKKD2bbK4VPbYo1ZDSGJo1EVgqMhiUknkuOwznay 
 7Q6HbrvjUfojUUR78c626rVCBKjxWrkHg5d6JhdADDGSBh/VkysdfeDr4jSr7/PHcSVnFfEVbaJmYg 
 g8OzsPK+ENneEg8yf3sDNdOBu58Jfg9LhXWvAXIsmGD/m/IHw0j6T3x2cuZGBXcy1ifXuxebVhFQFk 
 a9NdLth72WgzUEaodrBqYutnuVFkNGqWjSfPxSxR+WD0fpclnbwim6PIPalGJptuJUydgcCOHr3jWv 
 rQ+zii51t52ferZhpRWDkEQwr32Dry8Ht+g6rKPAhzo+GPemho7bwm8B7OPo66plxUMmPoSWIZIa3B 
 arikVfF2QptpnD7hUwUYV9XY7Ur+pnjfBU8ie0t0ixujJj3PGx51sRTt0AvHC0B2YIZNjScijxcBB6 
 NF+cuSzm+SM36ymx4CekYjbMtpbvM+9n4MrrdbTpIYvJfiX1Ka35AqMsXjpswZwYtpNLtde/fgcrhj 
 yfPJ9BVbn8gmsUcl5MPbcBJW3fK+HnTC30TFm8MFzqLCidjrCsaZt+6u1hgOfT+she/Tto1mlQ0ovm 
 RB1ItL7zaFjAcNBWDJnH3luTi9iJCvyGun643W7IQ5qK6nLq6tbDxWu9TeAPJsQ+Rx+Az/rpnC+B20 
 5aFudue54WFHtL7AHRNg7Np8Z+lV7oIcqt6OTXak1tdajHcn7ikrza9T8siVuPrcvCqvCW6aa8yekn 
 bfAlKr5s8k60Ubz3hn7VOkKIte74WHuPPU65d5fSb/BLzWoMVEzxrCYYJYay8HQ89ejxYLLYhJbcbc 
 Pcie45lqHhpt5Zz+4J/wzoTym8TgjwmW1WXTV7/MNGnyx2qOt9Jsbya9jQfz+kk0DZc34El2BO8OMb 
 +BNhcTTqTK93Ntn3swm/Y0HH/xHkT6PH0zgDW+aylPGe/VG5Nb8bTFm57I89mqNerfdYbu9ZRBU0/g 
 aH4LbmolAr7qxoqXt5XBdRdxpm48EsOcvvwcqN7Zmfz9Z5hHxR5rR1Zm08uf5JqLy2h3M6Vjo8NqfP 
 bndxQsNalj08ZPj/pisixHbZ3BiYKqWN7ASqGe9bR8fdWuVyNs/K9bV+DZE9LQFLwOW9AdgOT4qD6P 
 hueJ9nEgeWiLeuq9m6n65F/HH8OZ1aMeaGsBe2d5r9V/x9aRod6J1HEgGYa1/eqxrrXFXs5H3R0+60 
 F0pEQs3GpvCvQmKECcTkTLJRTkXCVJoWHp4PAjKa+MiHRjPIaFckBBPCJXIHuy5n+wyR2pTC1azWZs 
 k3pLeCJeguImNFvy5iS5VOpZT1YjKiii1p71haxV6je55RFNd5YbOKLQ88yKdDCeNTnvdWaCGdOcjC 
 L63lsV0N+lTTrqxM7q24gK1e6TfU1XAr+yIvdjOdWVQSmEysjK63LepPEMZ74TZFXMFvaiy1bxT5Eh 
 QsWlGwNwqazfToBK1r6fvdMoD4JZL2L0ZDuZC2lx3XlamLmbNlvaIf56zjVzCu5WQuzZWrU7cZKYa2 
 zGGcaUPrGf1jDcs84dVP8cq1OWY702824tJr73t4v6Ej8YACOUNen1Xk2hd33xuyLoWnlJ4NgnQ3Xz 
 yIszu6qkcrrOjfICGKTyQiEZUaccMk/VQQlzUXZ9ksmn05k9/mhOLMxAXSyL5udqv8aFlJH8DUdjOG 
 Hh/Av7oVQWqmFpwM4fpVEdzbwZCbXc+341ORyJjHo82PLosIjTqk63ndnWXbuNL6y0l+nryV+L9Dv3 
 DVJmvtj+5NqwOveV0palzuFg2KJboN9Whwz+2Y/U1YxoYj68sGE4j9Hk9Grte9nwCiPfoWqE22gRSa 
 Sx2N5ZLw/5yQO6mA7PR8LeOGB/Svsyx6PS5FOg8NsJahL+9FblqjN3h/KbV9yD+/GeljzmfT6fmTwu 
 b6bAaj3vmA6/OoLl7eu78NTKSNumWmOVZ9+akA0KqfZuddefR+bH1Gbw7Fyj4knNlKFrypEiVmOT25 
 NYu13kPnQXLHdOrppWFZ51uzcM56RC9h7HecKVc4F2eOebcLLiNjCDIFmKCY1zQpt2y91YZ8qbk+nN 
 bLuzZ9UDhgbc7m/1kPsp6aTX9PerJZ8qnwPDFxN9v/WW+l79W9Dzwh2rzdXT0p/w4yJp5IeHKJrsg5 
 mjGn0YqgzTu2meBHA6La3z9Yv3l/vRqQ9ufqipS8bo9Sy9Sh6/N8+ZdNFuIKqwkLeYrf8TSAhI92oI 
 6n1R6D8xbtMgeeqhfZWLSSBq1Pv6WX/Vh69Wo3TdPDH/1GsJ6LkkRNwcblWiiDG7DgTpJjHasZ4IeO 
 XvdoQb6U3yPmeF9MAgHb1hoGcoaaHX+KHRZUJtWddp8QdLhLfQI4P772cOyCxOzxrKnU5ZfAGPysUe 
 1Gfebfq37bDufS+XE4O7pvP3RqGnOtQfOu0UCg0pWcfFEvzWcBiFszhoxRZimT0fTX5dwyG3RWe0aL 
 wwwgb+q/fj98soE7e61P8VcB3fLcioH1u9E9ys+woSqUX8XT4l9ymrc1fPvWNu6OSvsaT6FuK3pbOJ 
 Fw/iz+8X0IHqBsH/HZ+82ZRrRZrROW8CBZTimrsJ8nMgZap9ccO3274PlbKGu47uBgjvKjA6bcQUL+ 
 6vWRMN77Tq9Oze0Y8fbR6r0qzZrvRBq2wJ5UpXJ9tTU27sbzg5bzzctQgY5WofjZQ2c6uwayovlUSL 
 7Iyed+6vbrCzxCjY/0W5QTbY/P2cX1QZbOS+q2FZdnCOBmuUydrl9WpZS78Wxjm4xubE5KnB0Xud7M 
 UXNVkTqxGUDdbSGGaTzeUGuZUd/kWDK/A1KEpwvh1YyDtvv2zamluUMi5b5O878/rAazXrbRUPkOtN 
 RjA239AwGr0Wv3T59XxOoeceV4D2f9cVG1FbJkzuZrF7KbTI/Mz/Uja2ODMyoGTr35tXXn+yl+0WTS 
 Ftfun5v5uM2e39TGh9JlIoYg7TbHdrfOm73gvB43cj7h/xsMhWx8/79dkF9+U3HY9+3cEQ7x99ZiVa 
 nS2pIAy954+6fgXPpAXt7d2fGq0OC+UtAi5pBCfNdLpkPvb/KRozs7J5308lWMMYQ9+yokt2+2lv4/ 
 HddDBSTWjQz4M/d343Z3XbbavnrnnkA5seV8d8XBNTsO/z40n5wK8Ri4cvr1byld1aol8BqnjSJ8lw 
 0e9J8P8cPyq5gms17P0T361b1OPhauhMOhjXqetgE4l3a7rs1+2VUIq68uPt1HWgd9aB9PDUrYVsKC 
 8FYfQCOuWZZ5ejXDp2JWtnQq63uAcwLnfP9SaNfTL4WLOPcQK9kV7IxeoYBoVs08R7dy4Tp3tx56tV 
 +zQnSCYUpIvWsra0PUNdNSBb1V/d4u6kut452HnSvm91k1GFmO7Yx9x+hsCS2P6fE729kOovOj959w 
 txnp7x6GcQjFPqzT83RNNGB6O9ltvMPaQfsvlpy5tl5eVxII6HL0ZjGqUXHdjyD+008gWY02MLo5s+ 
 XL1kJfDcuATwzsrvf/ZZnVx70KsD6J+i6WkOQcd19dAwvncn2seKw5VtyWap7C+bw4NjvVR9UfvHYm 
 X2g2r2KAbzPwjsrD5f2dgu27X1V9ifI9VxVVJ3dAwZAzcRBc5NjbCe0LpDHYFcnCfr9OXNz1eOoxqW 
 4KmdRF9mhDyRapYLtVwcsNCqAOrd6Vb6DDQDTpYMLW+l4Nbjx3+A3lcP3FZxrJEj2u4coBep9IsHVR 
 fdK3mRK8fJT64mlDXc2ObHBUFyvTzw5A6N3XHq1xgfBiSkXLfePyra2BYU6nu2JJguLuWnY5eb8uAD 
 fE012F2kcSbED2Xt7euxfriNjN8HBanUj0cu3OflJo/onvyb9CJ7370clKfBzGG7myitWh+Hb4ddZl 
 aZF9+JEc3Af1+7CwT7pySOdgdoleMnP+/A9OXCtkcVX9+njqlhI20h/Iy+QEprDZ4LergDbWmbTafu 
 JiNi6dtIHNYRag5Vev/Cr9ru5vZn2MYVqHWFW/+YaS9PnDY5f9ksSkdbZ/TEprlK0vNbGkyHWRJlYA 
 fOztNnn8AC6i9AKqNobpYsX+ZKindJylicKortD8UjI1fBgWHlahLq5bXSbaXPeOvYHHHOSW6O11Eh 
 jiP29N+RntuJefayPoZ5CBy/sHS4nFs7fjtbFEP5a83Vgou/GZtwo4hr0iSeNfcXZ/o3i1/q1ntfoU 
 DfMOX05ZrfszUgA8r2kcpjMJaL402IYKXudv6DFLy/QPszGG1EoyTV2XrPDDiH27Ck6ZEGHj22mvSO 
 fYHNXg7R1AIJpvwKRBEhQu/fM454rY9aJ/xhecuyDDrmM0aCxLwRJfxWjiqH/LovXE3JsA1lFJlatb 
 gnkTa0V67arnP61h2j9XOn/5x4i0uAn/9pDdFd7cbtuLpz1ZbI73Y/YEW6y/gQENp12yr5OS6gm9Kd 
 me+H0ZkQcNhxjWoXix4ztvScY9Pjym16Yx85NOMZ41uIwCNw7u8eV2m87uzzbSLYLdN7v3+25m1end 
 DjdPIhodbrAjU4V2rh95orcu/vs9TsU/Q68Pz+5dXWVpsDMxKnHBHSmYIUR+NcJDCZJPryIrDmPzM+ 
 VR5S5wVjNfMHZwVy43Tp9nH5fh7mn7Vz1jKWShr/ac7u73dFLNpQmB7JS7S0zeEjuB58OXSd2p+Foc 
 bIA/tEirRVkDK5XZuLB3rzfpWWFsWfO9lK+GL3EVwa98drT9KGkDRbaSGtMPdokNVTxKdyqr4OJN1w 
 6q/LP7HGphjlfhOjcV692eWkvasQvlqqkdlFyq5/UaulFPjAhsor54p47JP0ri+cW9mb7UW/Q3UDFe 
 u1qecs5FZvP4bIoiHZ7AQ8fpIT0YUf15eZkj+/qOvf5nJv4L3zpGLNlp3zyiKSIGIkxWcmRsdSvXyP 
 qEZ+HMdDo8DVw/pdldmnc57TLBjvfjFim+gCWSY0+NsR382+yfzdKu8jPKFnVKeAsPX8+AOHy/KXPw 
 Ky6db28T2LTv1yyrJM4dIPb4E9Oyqxh3RX4XgV/krMCdtsBBQ67tdeBcerM7LHsy9V3i6PAHJM6Zm5 
 3VdH8E97RdUyfw59TzJLswOntdN567+a9nxsC44pdtJPR0gNt1K9YxrL9axvNtwbcTdusrn7FUxwq1 
 Iek0c74ALbxcqE6xfIAL7liAKr9O9g8GZ8+teWe1cbAHpibkude53IEHoHg+cd4Q6d8nTFrEldbr8j 
 tp8d/VBss+9nd8avQ5arP2u2bySzdib8gvQXRqd/YOSqypMdWcdRp2z5xoSj1fu+mF3a2m7GCKVI7p 
 laE52XYEBarOYDwzW79r1jdnu5AbQYuFxdjSUvFfYXm347O1yJaWOQv6xgk5EQZfna4KcNWdFjozYF 
 QhTdiWql9OgPyE/QdSWY7ZbihYjje+995fNjGbI9cv5h1C3/G9/1ScL21XOnPLmctbXLKfLCSwu5rp 
 CXf19Z1rzETrw/hpjOvnvmK9ZjV7cvwyaXtn5BT3NI+/5jG+1UgbKeFBIvR65PfcUFp7WSVxw9+mBO 
 kZsuyfFwnbyqOH9Isq4j43CkJYaHTNKVBfc7QZpf6ClwsehJ3Tvar4C9mP8ldAzhs4ZrqrIbSw4W9a 
 8FIs0Jqw8XFa45nXXjLDdtccV8/0Xbic0rZCPxjq2lfuQXVm5wDx5u+j3DjS8KhUU78qq48QOewfI7 
 7Q3pCcH+V5rywhm7L14abdaDhcR2m4D/BQaXisJnsdxGTBuJ6JH7EBJa//Gwx4CoTukswk3YHoxedZ 
 vuhV3rlUD8JovLNc7JkBWv63EHzhlJdwsDJEq3Na05eH/UZFGvJPK8riBHWr7uvvSpp21qIWT75f9o 
 51OiJrQFTHAr5fHsdv8W9SV65Ed8/TfEO7N+yn306ZjbJd8+uqlBx1r84CrgHIKCjWQ/Y0L3LOGUnp 
 LaUiojxPxP9vslP+mQMkOiSKECmG4K3l9lZf9qd2pKfj6W6lzzLe+e02bQLg1AD5KNt1P6ouZPNueI 
 6WaDOBtWrNdFP34VsjMg37GFRxefFKrWqj5skfEyIisA91x7eWsfd2MDmfyjbfK335vQL8NWOV62/I 
 wQRPgFrVu2gGmllU+Y79Ah6kna6/RY4/7xT7ZPghUL6TNenyeEvB7IuvxvXxicY6Da6hDBBI3soXeB 
 z7+kS722iWpLsVa+1I9R7pormrpj5Aa+J3Rqxqav1xcmtVj7XOSzDX03nj+rpFE5VLFqf0h202YAFo 
 SDT7vId7gfb0528ZlLHwgbiW2SWBSVenkfaOAq7KRUXtDJt45UwAYZPc4J1vCsGHGzUBLGh3TOhxq8 
 +TQEgAWoL8YVN2PdJ0iWfq4iB/Ry9Ni0ayJF+Ua8agf2Kv8z4/C6dXW1J979LoTQr6b4cA6/npDG1t 
 NYYJ+4L+yXEsGN1Njve+TZoZfw2+w/ienp1VfhaW8q324JO9+w7jiGpN3PN9S2TStPWU+mv6kvfyY4 
 MxpBfO0uo7/Q29wY9IPtA7SHsCgpWsU7CFQeyV0VSO3czzDbur85aUa/SW6Zotubsp91osP/MTJt/u 
 VO1OfIU0Dxs1ttiAfHj9uWQBoPfbiL2f+xYToCc3gJPTx7sk8brmbtJ+l4+z979IAltqIRq9ftzRO0 
 V586ffImFzazv8veG/lKuTk+fSNpr+HgNnPri8oz7d3ORR/Z4UlKT1CjlPGrxv/UaHQJG7MrV0eWTd 
 8/nGjTJ2a8DW+yZkVfbBLn22PthZT0W+1g20pfOvC9dVwrqTc9fo92iPGzq3c12o3rY1nbrLWRKGX9 
 ute5TkysqUZd025J8R3hrItl87ddkcRqeoddvFVR7Q5kUMett0SOGk5Zb70Cu6Sl3hNfle0aukvl2I 
 5MH8zMpsYue053zMXhgs7/cGLX2uzOVXeT1sUFVGzokNfo7tCzrSbz14FFV9KYLzBEegz9VvrT6/PS 
 PD11TDrdamhBbeISN6iqFNkG4xb1bdxe7C2fIGcAM1hoaH7jSgklbz8Ja0Fo+89c76sfJQLzi9uylj 
 hjz0aT90VG7AteXyy2M+XYwHNF27d18t79TePyStp3uQ28chD9GeWG3rbLqKIebk/hldVbC9hoYxkb 
 MF1A7vI8eLL2LO1oB8O81OTeMmUD16WNOV4wH+e7oAk0vKh1zHKHy7IoGNel6E5zWFGegVeC8RZQcc 
 MjpIxyz85l4tfoYRs0NTVSV52e5bnHJdVTZ0wbjnBbu+bHeGktEV2pZW+yffrsuemm7ibGb9dbTZ99 
 bXMFVFbg9jw8v8y9xjXpdDnvt+rji0+n0PQOiY5nkGtN7ty/Lo2Z7CjUJkgGq3UYcijJaiHYWKyW5X 
 dd67dsS3+qS2zHhFXxRkrtdFXHlDQsf2xDER+ycH9hFfbVe61usAJxFjMWsoORyfz7pzmDrfP5uwb9 
 iDi2zl1PgpvEhweWNnNQWGj10w9fVPZmfwZGao+AYMVYHktyiSwt0TRj253wcWRlvElqy5J5dY8Afy 
 bEHOU5y2PsG/NkM0XHjawMY1imnQuZ2wit2HS04lZEulCxkGJ1z1UnDDxp8/FM3SHq02WZvFBMySjz 
 kvpJoo0LpKHSvrvBRu3nQxXK7JBvEEkL+PibnoSro1QDrKJt7ZXt7+hs/5/28fP19rh3uxeZZ2upVz 
 uGS0peHN1g0sjmC5HOIKfrA8XQL/tr0JFbQBBv+ttcuAufVWNfj83ONjJVp/VkFlvXUZxDi0oLR/X2 
 AOxUNPnnbERk2GuDOWNDj30bb+7cBay6YtDmMJWBC4HbY83rEno9PI6svOPolfc3W6GGAIG38PF9dY 
 TWIgjKpREpUI2F8wCot8fk9mWLOPNJLZzKAR2oxhQfXxYD3PVc2tpT8Pi0m3+lGVS1kN5zhpat0SWg 
 VAuf+j+7LurTPmJkl7cEWGmegJMZSsU1MqBdtfQpfCv0M3FyOc91uy1Us6U2vNVf1zCfVm16ItFWNq 
 Xpn6pgT0gmYx2pM3djV5mRDLRrFP1evxgwYasj7Wr/emvxI5bq6n+vzlXeSaqL2Xva9IqhNGc4cpd9 
 yQZaV2e3girJziFv9bthZ8uljXP118Pu+8VsvRziSufyE9zzpkF3Cc/Tn5Uiw0W9ha+18VNB0XrtNm 
 n6FR+t9NpMTNqxVA/32ng8vKF5UVMAWwwuWxn9Apnoohhp9VeSzKHtz3KR7c/UEd9MAC2A/WVymSnR 
 aLj81grihUecI0lhgB4x8Wj7M6a8Zgt/93gaOxKxcXtgOukOX08PPHCXj3bQmTtXuabHKsaZA75prV 
 VZvJFx2+sD6Ef7xrWuvZjsaruxQeFxt5gbY2s76Zu7TSUIuVvrlxvyEz4EAeuMIV+yW+Z0HfOvSVAV 
 3wk0B4Orom8flIsPpxkT5xuYBULc/D1ybRZOdnGo8xg+ulbZxePbrs3t17y4XCAWOsr3efVQqsPcXT 
 08jbdjViGuWpRvWjnJFd8rl6rfyOaa/bPh+UAluXAvKjUPwZC8I1H2HyonteFaeizbSy7+NinhYi5O 
 faM/rocJNZ9R5ue+nlU4avTofWqjXq3xDXX4TGrGPm+NzqZADs3m+v/rKcBfxvVc6CYqR6unzBWivu 
 nxexwP5O+rjRNCvr6rZ4zH9CNM78PQ78hhJwN/+Wb/WRmGB7f8ES9wWk8s7ynnSsr5aly52HUtlhF2 
 Hbd3RMLhuibAW16Lh7VlPFpzp/ImyZJ01UMwGpgLesGH99Bw3hhbU9gr1J8a2NpvFA27xVnrV2cAQF 
 gd91nTFF/SZWVNpLziO388sh8Ir3warX3riHrkX45XjGDepp+B3nBO7odjZVmyrtrVaH4kk+9F98CP 
 4m7wd1bfVT5QGwrOuyXoVjOlduS+jfraHCT3pE2u+5T7oUH6SpCX4W3F0mBK97ikOdamSQ+6keGLav 
 Yhqc3G8fhaDjVVezEWdicYOuMubRvf+B1pTNCpT/fTY+dR+PANfvTdarNtY0GxMK+MpxiUUW7++wDv 
 M5EFskuzy7c8vcLRFXrB0PIWsm/ypEORR8P2dguseNu3Pr8iG7oOGHZi+yg2kIUwL1VpPIwwnkmarC 
 R3Rif64jPb7fmTYwKHbSn6fA3CsKAl8ew2mRSyY752g9/I3E19TWI6pg2Qchqf6HzXMMt3W91718Gl 
 67rJU1NmBmvpvLQFVn6VwvCZZ8nFy38u6/Zlk18nJHLvqGl7M4vtta+f0sXWlmVFjhf9W856zL2QMO 
 N7bNUJzwLivsMrCuPePerncQMyg4OY1KRZclshTSNBRrDjPgXJAZ+rtWTJhnw/AlMZ41oQh4/2Yr6H 
 Oh82WGDpqbhoItFMHx4XM12tg2oH77vd8vytZfzrpDL/B9/eoTm6Nxl7okfUbrRCKaQNrAtcXsyax6 
 D0Nb1bX10ZeaxrOR0Rt5I4j48EEXpq18sao4fzQ47w8OivjTikjSnlrJzeqDAx5+Bh2tOrm+lgPAGN 
 V+VOX/qpGOrhxkNp0OWYx2ykedNE8WfxjLQ1XDHGuIG1oLLEvbcP3blN+freij9BgzrrSurbDNTPn+ 
 VVqKcvNL7Bq0sxURNpVhaWNvui4W0B3dr3sUt4qjWbMeNSbhWRxeN3b2USTLzcWUJ9yjsdjW3cc8GB 
 N+PtysFZq0OeX9emvXO8/fGtZccgP8zK+bPdi7GEV3vR1UGggZv0wLrHV7zLp4sKWvIiVmJLnfe3jc 
 o6LjRbPS/es3TvpkdvsGex+tplT+Ov7bg9voOvbtBWqyd8VOdh+tz8rVCldecGwP+pf8A8M/J6DWAS 
 CaGrXoclevlWkr/cq0QItq6MGHS7Z8/CQNOcQMA6Hmf/szudVaNk7w6+grCbtTdrXLna+5FatsQOdm 
 dPU62Z96dfu/nZYcfPJd7Lozk8VQb+YaVI7wvzlI2mWV9YyMaNsHKv74xoApm+qEPiNMKm6tdUXZZ/ 
 mukJVZhKcIQ2ryOBoHwyQgFjsJyfenaAP5k+OT6Hynep6+s0Au3m3wsmxXjGPpMMPsW35qNJb1DX71 
 dp2a98eINtuFclwbN5mU6Peur8HO2p68lRvcn2us8jpwRerdiSM2MmvndvGmq6p+zLAuoU1S7Feqsg 
 xyjc75WNbyS/tBqWNZB2vvxvx8HHadsFGgtWxAVRJv+mttxlen+KIgl+z9zSb76btEHnZc14xIAiFN 
 l6DlG6AfhV7SIENdX9FJusaMY1H8yU0Paq/ycKv0uGmnG7bwUap6cziY73D26EDZStPTcAXo94PVlz 
 6RUcunhWvqLZ6v0WPzCKXPwjDGrxQxBUWGMO/SX8PlmFwKYdzt6/v2eZS1NfHdCdWfPG4XIboQDnSw 
 w0KMNqWPOynIhugT/U4RrqXhVfpk59l+hH0BmIc5hOR45bSMOw1e9c0i+/jWpLFtCtgrtES/QlxXum 
 y48V/apfEiO5PjOeqc+hYfZ4zz3axOjTTBnfojTuPZUnETatW7Vys2eju+VJdCifz1nbzTr+rJCvmH 
 UwfKzGEeEi4hifAXAx21l9JX22rVyh5u6U/nvEjkDw7orEJ7nFMrPpJUfePw2TNGYzyfcP2q+HCo7O 
 Kw/9eHNSg5Rm5faN7aGwWuduvaHbDYo+htLgZAAusZw6WGDFZYjHORt/391z1s78kk5nOvcpuC0a9i 
 XG90v+D5TIWZiNC5VdjP20voifcvtnqpbKM1Ot+WjswkN+ZbmG72EypMCJdY2XSUXDwZrq8Sf4O0kU 
 qlBYF8SCxO9nZrUoP6Vdhc91jQadysPcrZQyuIWI0bZhvrzXoiGOOHk4Vsv+nYZ39HtdNBF8NHYM7t 
 p1uWwjSHd4yMYboza/tH2lK/QyQ/rBATEOoNalpYBs+3TauTPX25bWynYXERIxnY2k+I9BwK87ElaV 
 +YW3C7hTVGUb4dE201Tf7Fyj7xeA2hHcM1ahWyrkHTX3yTlv+8YZpgtot9v+5iMh40Tcapz9JdYNyz 
 7p9Ro7kqbzcuBRZ5w1sQBihpq8WixYRX9EKbrekn79ClYHRoKz+TxqOQLjAb3P3SFrcBB948S/v+tj 
 uuvF3tswODguMKe94RSuJniUbzZxLiYPqvU+d5XwxbWD1EVHnQXvd+aT/9Xxl/esmJ9VaQ9RqFoDeh 
 Fq18sZtkE9yoBpN8vn+GaP6ZldCOy06uCgAvZ7BGr0R/e0k0URaKIs9d1wYljN4hHsvXGeHzv307ZX 
 3QD5ull7zeO2zrcGxy+DauNJh5hzOhwNn586TrZlInbfXCPKtbQK0kuH26CVBdzDgFYdwXmogM4SAU 
 74cl3AQkZ1lrpj6UWzvyLFf20zlYyOo67THD/GMCxM/9/fPVmfZeJ28rLxS0AYybgLolSh3MoEj985 
 BH33DPfLDNpyctN6zoed8Wwjfj493XwWkTnpp7v8w2j1b19xni8tJ/qKGOdJ3v8j74PkxGEbqQb6Xt 
 wQM3EuzvMn0Vj7E4DkvDolzocmbFPQn2ag4G8hJqPRKfLoaB9HY3uGOISx3e0bqmUS0m/HBsRkulrW 
 vRddcyVxy3KKcQW0fm92qNkQN5OVL0Pd4NVuO+fFgdFn9/tima1rtNKQbjD7IvelU1jK1GnY0+Vkcc 
 7+Zi/nB2wPcudxauPsoK1NToP7qaBT0ssF5fFBPo05ZCH/NXmIKDT6cjfnDDWSVwU+7XUcm/dJ4GCh 
 t3TFO4X61mWAe1OgEn8lPrS6+xR1Awkdc+KYw513SNOf852OgS7XF111Cy3iOmCbCZNvFo1EcH9Bkv 
 FvcARjFFa55a6yFqyK5/KZsQLSUiaOfsFsFZyltVxhqIBpoaz8HXHBKTOmXYzYfWLwPfgO1WvuzGO/ 
 6bYwU+mCpArgn6eonm+r4zYof4yZQq0RDb7y4ma/fu1GT2a3J9s/pzVvdXmnBf5HDFtuk+r7Hb1uzD 
 oVUoug+laYwGGLw7RjDJ+71EtXx7whAh8d29z7f7VGrhaCfL1yesOz+hy/+clvFu3HDWg0+gwU9PQz 
 0dyHVuvPJnwyZDpjxU30qIfYsbrQ/YnaraFyj19Pb12D6VzaJVemKMTXxzL3BPa1GfVxr1u9JML+Yj 
 WC9Q/1ypaxOL7GpjD92MexUPbVXuZ1HD+1N01tsOJTjXhLog3FFQW4muzvT6bku1dDz0SemS7kHzw+ 
 bl3u4vrn14TtV35dkds9+BG1ngwDyMOHxzKrBEWwstnVWSjrhHrnsNJ83UADJHp+vyKx836gP0DR8H 
 725XdtsCamV3lr9Zd0O+q6pny33j/Za3Wh/x7SpTjfQX5FHN+/zcVieRn8BLFXbw68Xr4i4cYvX+aK 
 dTuQ2Wu2Ospvzw4pi73OSPh92a9j23AL7OsduAeuJqkfiik5LjPylJfJsC1uozfTS2ipodJRLvP7pX 
 41XMQtepQR2ps/O4gV+mo1PN91xiLupnyQr81oIlRrDbKTKEbvbzb6ukRlnNXlaYk7F0GrIn9lNA80 
 BeHBPqkGjcf1qI+r8xmgOYeGw3AwseANWxLqwoKjqEoqaXReAattWsYrWCOcsVMX9sskxMZ5U9CiY9 
 6v1fL+BV6AW9g7Tkn+ewzw9QFB1XxWg2soGO3Rh3SoM8K4IgBvNj0xH1zN9OYKV6qO3REeM3VMwppv 
 UqT+Nzacq0korcn+xvoWtce6eD9KamZod9zLndURESPF310WkUyYocQbWQP3zkbe4rwxLzeyFcq/lF 
 0MnUmd+85LPHl9d4CWtVFmDmCd6GeHRsyx7yCwRaGf+Plv20EWk0EbvuOsA2+4yeUpzA1+MLe6vdz8 
 gvFPjiIJKG6A52+ZL9J2AaQCK+qTd81xucMdvt55SHEbxefCLxuP6Zu2/QubjL85tUjKjGioQ/BtlV 
 1rLe7x7Z4nYxgCZdbimRM9CnqKs9EbCteYTU+6BLu+S5t0Q//exzJR68duEcF+IavfRTK7BbFXnt/K 
 f6NcEVBzj/KZLKFi1ONkXAfayFlMXkcqEb68VYHMfPu+HQPtsyRx9cqOF8pg4pObJ2iG5OPG4EC/CP 
 Xu3ikX+2JzOhgX/Injy0qbtzx4Yj7lisM/biqY1Xa3egjBba13NgbCWYNY6qsYsqS2eeGsgM+34weW 
 vc095oxTtkL+wKX1QhuKJ7+K9YJX4qO2Cx6M7Asg++6XNa8at+xW8800AXpRllVgO/tRgXx2rRDA7q 
 anw9mf0F1l74Wp0OLvgcNwbu2BTkTZ3ormJvdmI9W8NlSD1ZzKge49HPXvZZTcioQQ/bdO2cVxr9WR 
 tbJ57cbpGLag+NDopf+ldiB5ksUquN8dt4iWybPxm/lKmcxuS7HoC4q/PP69lPp1dqT0m43tX3lWzI 
 IMi8OjeXzg/bGe3LF1TuAQTz3H/L4U5ZDViDlz1qZ4XzRAba2tzhoOFfT77zezzl6UsNF1oD01tRqQ 
 SHxw9v+z1a9Rr7hAGRRI1Ux/L9asy6bhNznPRyd+9vze67qzVvg477gKM3sotaWaiNgWvw5YSxTAWb 
 5rLuJhGxoIgUOdRRzbUaQGh6vUjNK2IQtQQ2tvKyH7szNrPdQxxJMoBD0XKd1mot++b7OVUlWwZGbI 
 zOze0es1v98IU//CVOedaW2/tSNAE9t2iM5K19kPlT8ip90c4+HmlBH+gVtTHaWZezRhM1qT2oWsaY 
 I3vjfdkxyfvNzJvocLgWGjKJOuqzTXajKdzrJ4ftVHx6V3bPWdBxavORJXqRmguj38jkpm7xT8vCjO 
 rZ+DPPqefrTxtgsIONd7hm2/3jz2pCN4Jqh//wpBoz69v+7YO8yZHDprz6K9hX6b6/Ryq4DE5XuLUT 
 FbaivbMQB85cRPSazN+2+FH1DWOIvsnMeLiWLmeplaw8gBY9WJKYOhWrotGHSP4a9sZEwg8pmChGc4 
 q8B+I6sr0jCau71csa8fojt81uXFj1NGTHXXZKKNErbaUh3Mj/VY2s3T+kjUG5LwCthWOvfZBj/rPF 
 VbDmAkhhaDMNc7WewNmvlO1ZL7fexUGD25jDEjvynrbqbQfQP2ms0kejj2Vi+0eW+ERu93NR3Mm82e 
 VJMZFlHGPRzu9R4wt17gjjhybTdXXb/pilGyC/hXcn3nM+xYdSWU3y8kE3rQ0ZhANAfau/anOrIhtd 
 IV0ftmXrNw3+shu1YLBmcK/n++kSyHbInnNo8kg+TtH+I4BaaXbUg0TrJeXRS3IWOLTDIYV7rvsVyc 
 wvuiOHnFhT9fnvzGq6UWVnfieuNhsC4iiDFntb7L95OVOV6daeMC2we0K6AtweQ9m6RHNxNPuk45uK 
 oiv3KoYrZuv5Glcjzk8V0Ov97KP3TF4vozDIyKlm4v0l7IRWEUf9zaI3LMmJBwE723pNkXuusMG63U 
 6dxdfG4o1bInr5hyodH9P6npUxNJYA3/n2/vJiwEL/v3CaAKujDLsanDTOw/DR7so7NYDPJCjg62x9 
 JOesd2KJKvrjJqmuQRxe7uxu3PdaVghSuh2ZK7vi0TNk3RhGKt0TyOtyqs22eSS0PWwPlE/zBrpp4+ 
 1sJ505go/BZ7y+tedVC+99mO66T8qqvikwD8pty8BuiXm99+yA0hDapuJiDFkn1A4c5cYU8V2o4oz6 
 25/QrJHRkw6BqqMwTQi2WkfHTv+Wgg0QFqR03Krm+VbwrvSuEnDpq8bVilFxI+33zeoY/rm/oo1uBY 
 A9P3hCwfa896LRDLWXS8KaI3n1zOLza1kdykMEBWv3VW3x7FT3+jx5/v1k8xntZwqcbsjzs+ndDU/R 
 cvpwwoq1UI8GyPO5oETf0hMed7tv9dj79DTvLtMubEczD0VFQCeYYus2ia+yBgOXsTckHNx2aknzTP 
 f3g+mkgzWByCkCT8AuOdQyWXl55NGlQGD/kroahy8zaMCmmrFhIsz+PCLthmP3tT1xAScdYSX9TyQU 
 Gq7enjdqHbMkGo+p+jzbHZqHWpaXo61JHBCDBKpm4C3gH0++bQ5Webw5T3Kv6k4GYGIbYHwxtJGIfK 
 RfrvTWH0dmDdsbaDi3g+nx7ApEoMx4I/qdY3gCYaF2uuLZOlX+HPAdB+eTv5UdnGac/7bWWZ0c+3DI 
 JYDC3OmFpdZWXk8hkep4ZlnQb12z9/iRL6bC86Z5ZVGrtjc4lQi86mrvkqhSpmTPj2Z5PXxQ6wcD8c 
 iEv/yDj+et/Rooq86fhnJ0HjjQl9kkj4rkGUh5KK2usLSL6x9l9yHdSqzY7EEdr07qS8l8sTfhaE8Q 
 HYRWYcgiNwNX6Pa8Kkvv27PYixifDy+DltcfVJtI9pSQ5fa5yWZ/Nkud4fKKg080RuQYbpui3UynBy 
 Y8WV/u5WA1sDFVV3EeNPotKDcnsTrXR1qPAnKTdzuEdkF6N81DV/LDNh+0uAMVpeo9pnwymm38tt01 
 y4eNRQJkgE8Fot8dxPq86GSh918P/bqHyzefubhFUPbhwxytePXDYSqSkcnnNbu7v7sBcs5eYT686i 
 wphgxAtuz8ldl7b+q9T5LdusQnvhKo7tsKj3E5EK1AQztli1nXLbePO2kt/nnX86w0guMUd0YgGfTZ 
 hr8TMnS8iWFG6d1qfSdM3HSAoSMJHPam6B8QMCkuXO8Nh8wUvN+bd8XJ++Zvu9JR1g8A669BwP7cGJ 
 r6vC5pgr3dVmI0MIP+bZFnKbv65KMexnXfC2Di2Hdw9/Ff7HQp8eKYjIcLRvfXSN2T+IrEt9FfQyjj 
 +lg10F3tymcefdHO9gnIQQYnd0F72Rf/lA05gB78kC17Ryq/LfWXcSziqsi164mPF3ZQ07Satg24J1 
 E3826upSbhnwGME09Ok007HVuwe+6t8z2bXCu8uFxA2idwWN2iCZadE4bdLfbwZBxusufmIca8OiTi 
 5a54lr5BZquvnGv4rYEEb6iUCoF+I0h67NSVzH/FZnqqGJ45qExVMReGvqtitNkbgHmKfXzskdv2tA 
 uoPqgWozLA3nPvfTNlffSvIUXyBzisvV5o+ZfJAywxd195P1PnpR0rHyis1Q7oN1qDcaQBLU9aCOxY 
 1M90YeLzNdHiW8auZg98Ua9r8plkGwOMtAcnkk1IjyxP+7p9TaSJXn9r/guq6NqO7c+r71ynK3uc+E 
 YzbbnIoXWTCG0KOTx1xifd1m6NpH359oLsvn8uiYvuBIYzoYo3L9ONunGnHwe7uix/whr/ez6zMYOn 
 d7xx5t6nd81swquvmp80XGi0x6Jem+6rCG3U9EVsu1eA8HlqrlltenN3xH7uDD7/GFpwt17ZF86R6F 
 d56foJuo2IHAlWrfTESfalVYl5bb2HC9CY1FOsOJ5G/WRme/zibFjB/uQrITT+cGA+ls/ZIlxFYsrD 
 Z/fUpvihwLK1GggfWjvgUv7i6qIubVOzIdTutKzYfpyA1v3Ar4enWoKYW/OMWhXR3VvzTDzZ/TkEQW 
 9daTa0byEV7Jhu2xYfCz1O952h5rAZuTCBN1F4zQt7Ymyvg3cN2iEGbbaBr1eptzr0ymdfukdtzWvz 
 kc9eYPoLfk1LhttlMtkMvCG5RJadGzxcQ0P5OC6Xo7V06h17fer2mC/UIG1pVyI4bDd+Gtdy8O+ILz 
 YMquLW9PrZkBA66cqImyHeLA8Ibi+f2GD6a2d74bpFDjD9zPWi06rMgUUiBWeajSwgu0oq46+1tUek 
 8LfXTDy++yyc91oZ6Gy2er7iNtSR2Rg4jLd74YtQNZcBCZmjMxuOOU5bfuAqP28ua47cA3S+rdj+G7 
 9bkFbjx9ETcywkJzoyOJqsNzrsf/sR4td2UHFaI4sjROOXUMcXZ0qLtj+3BL1jWDoYu4S+oiPyr9u6 
 DGCiuFXSJbUVbkkV6ug2omKqdpfWmmh70qOmjrqq0MRkABXa9njCt0uj9D8LT7wEfCWxRVH1vnzr6D 
 ZfSyd6G8YxZ5Nsresha09jDnt1SgMEL9f3tN7ZSOXMUtmEx/59vWj9+jHF0+5CvmxXm3zP7P4aWVMs 
 lQZtOsNqwI/ieplfOO54SVquNwwgKv1ys9rdr/O22nWR4PONUisTOgM+txwHNMz6ds5w3zkmovcwlp 
 6uIvVOomJB26MDVTmTI86n9OcAk+KWxt+2YQPJ4j/7Sn3bIRUwEYNrM9eoQFVNlXC3p3TlS4NpqdTr 
 XA5be9rRt0a8WXj90QWVeHDuMJhu/JEz2bnZMulhEbbes5bOvh8eCc09brGR4BfvUlPkh73vd/4q3B 
 mvKE+gd2vh4FjJXLNHNzHENl+sGVunphq8nOlRc6ltc4pwmc6MyG+ihYRm/ux8KHgj2Mz3YVIEw8ad 
 6VxUsZHNKLXbtMNpiNJeOXQKZKLXaBrRGPw8ux8Ffg34CbGKj+W3BWPrb3b5frl13rVk+gdsDI36ri 
 JVRc00/bNypW8y4oVq5JEsBCmGzZV7R0R8tmq9RpyNQ4EC6294nU/+XwDYtbamxFt/+GqpQ7h3ecW+ 
 j2tll3W37SMoiPCra+xD6nZDfNlptit+FMO9kDLYtp0OzeU7bC9/R+mzrZpPahd45+lCVOMmVSkSVR 
 KUhFR8SJETyqEPKT67Pf1v/eePfudV2bNWud5HMdv1LlWX7xMi7N0t1AR7vSErbqUa1w9MYtEal/lM 
 EYaptlee1efBAHZE2abgfsaPNtGdXXdHZXzV2rF77nNnuxdsovC9bO9nDXDbXAn2l5zg5DzlTZ/77D 
 qxgQa0GhErG4UX4Vb7NjeHvTmW3VnxhpV0U5Aog0G2c+qiLCB//LcttPkNVI+E7W+qUyTKSnsmHhpb 
 PfhtWh48TVrKRR4Te+tzw43Y7D9tevGQMaeJWNS2rv13NLffcyKpkRV7l7rse4QBRmvJ682sIoHe2l 
 d5iMrXt8GaicdY/ahdluTK/7JPzd0MCbG3Hinx+U5qGDFMbaBZRLtNsG0TaKt44uuDVvwmvFsBzwu8 
 rr10PbbnEBmchStBDM67pb7JuGHQ9dnyMCDI32ehXx7Gd3BoFF5kQW71mGUddWLyjWl5SB5JmckD02 
 xzwLSUOyap2/3VvfoL8puJ7t251In69vm8SZizq96bTuHQKwnM2NXMJNEBHLAp/D3x0u/OKoEB5nEn 
 Nn0O+eXjasX/uB+G2nWB5oIEfTs+4CEe3ZZtkfudF2LU1X7ARZ3atNBBM/J9Pi688PjoPqxPNL4bg8 
 Dna4UzqJ1Pb6ewjRmV5vJUjo15LTiN112xkNFlgiZsuvHszosgXLl0BGhiZCdb1L5hrIH2L2Ul1G4O 
 0WJ4yhxWAfaOFqf3k4tl44x+/2LdfNajbqMO+XWpxWu4pXZh2J3E78RNDQy4C9V/1RJDpUhE32G9Fm 
 hTx0cFLfd9X332d/wQQeAaGzVzGsycrnUnh813AynMaUuP5zbAamtQxAyqteg9+AvyTPNMnn1HreZW 
 3vRPyYFkMd7MYcGr3El/XO2bfnNNGe7aS4p4sskymJLhOO7MogloEbBk9dQSO5LmWJBfDp+esUNVdN 
 B9ykSxqopf0dkj1lQ7hzJsWFKDWHvqvYPx31ualDtUrr04RjyMTS4aS+4swe30xuInICPV+9ctoLGo 
 J0WGqKO3PtEMrDj2OJ1umCJ0gTgTRCVRpCydQ1U9ukTco5oRkTv0M8HOBq4X/eLTh8mZ8iZcaGBmhk 
 tNOVDI92QbI3W1JCTAWyjP5MZ/3KSbXWxOFqID9knM9XDqeJG/vvS7O7t6zALljor3U9J5zHreWCfJ 
 /UozUiz20uLDO2D6+GSeo2FU5fLYfnI1ABw/noN26hjDifXb/sGSydshyi/t3K3RhcOkVeZwh/RcSU 
 Yt3PMdoIM7Vlj2rlkdl77E/pbgs9+U/wzWewJ1M+J32IlPxDTWmx7cLDDhp2NM7cu8m1BNNuqOt2oR 
 MnucPe0Or6B13RsY+cEHTdKbuFSwfV+Mmvp4azLVWF/JZY/TZ+foNS+yr1849dcLVa4sbrm7iY915W 
 FNqMCfBAbz84aB19e0U3rUW8yB5JmUNO7XbdqbB27DjBE6yVvjv502+X7NOymTWGPSyftud6nfz0Fw 
 cZ07lZxcK8LwuPd9mCjzcOD2t5tzrfBkCF3ULOO7Mfx5gkE9No6plL4VpFQmURWsDUZe3/f2gDIHfy 
 o4LDPPhZ7NAw+N7vn+Tnz0gOb23/qtDmYi5i8Qu09hMT6J7Kb7+Gd+bgEHZ5ka/8WBY5ssCHEiOz0d 
 ZxI7ElM/RaLPQd7rKwQ6Wba+d7HFbg2LStSed3UnpEBjzoDhJL0FJjfz/ist9p2vT7MyY1N23Tfz/d 
 afncfSeQi07h5HnSgE3n0a3Nz+oJ8rcEsidyNJiAQFGV9Od7+fmmSN383Y7iesBLgrPpNgnXWQPq2h 
 zGYEvJCn71mgXA/x5biFxj4dECYG0+TPPxJ0kWq2SS0qNUw95CfE3XGzx30TDdAYmeyU4X32AE3nAv 
 z7ezFv+nFGtYmaDVnBg3lCQeEHI/YMBO+0mj4FehCz7FGuf3d7EPQbSXGdcnEBsDNOL66aArGnFmPo 
 nEyG0sm0Y+u/dadvIQmlD0fDWt9/YuHyqgTf4SpTffLU7SVoF/k3QfffNwMCGSPww2t/OjocXAr84E 
 RIjQsNQy85LKQ+YguVbbQTF81GbV9PRSp5ZUOX9s4NozoIONsLtvf3FDA1SY1plqE3mY2Avlcra8/2 
 ielR/7Z2b57DYfS7R1T3XnEj1oltYlkI1nVk2Ero5j9Vd7lXmOOLpX2+Ig2f39ZdL3C83N9nr+sXE0 
 6yBV+9T68EBwvFTDh8cnz8W5OTrDs36/gri68wYLDjcbCdQ/k8CCgpFzkkdfTS0goqq3baX2i7+0e/ 
 8ZWsHhoHOQpFRsYf58C9G52/n4l57H6bR7jw9TrUngVUtV5kjsQ+g10Hr2Sr0lLVDyo95QbYNk10Fq 
 xmctoWGx742ZTOsRCfqRXAaOQNej52gq7NqaY9uM0vAtJc41Rinj3To/pIjqrF9jKrL/o8lsfFsmaU 
 j+XYi5t287T+KRVYPPe6p2bTYLNDfq95K2Ymvlw2m21PfdNTD5cWB+po8zCIuGktSHeUx+Po1j9Hdr 
 a53FbPth6/UNJ74SsAozgK3/uuO0vcMsIATxSQsfYosGVqKkrjLtvXguINtKN1r2eV+32sUoGclBdL 
 17TgFCm8Ir8dpZVcmF5Z/g4m5288m78FC2VhsKXbzaRJcz7zLvKuf7I+wUwQdwH5aaZexfp0Srau/u 
 qlUTiwuX+ct27s2XX7aSfn9UG2m+clj5DxKtuoHZW8Gt1MNE/xfnUrL1POvY9NCbQWwfrwcLszeUVP 
 zqHo3Rlnly8U+YZutk1S3yOHAZ+3prUtosO4bW8DzUvqvNBKVlpMdKnGVE2ji2Nc+4x6FvW51bQK4D 
 k7LRfLVl9RkTFI9yO9roV7nf5ecVM7OphTLFXpH6pb1s5X6Zjqga1fexzH+5nO+Wot9wFlDZ1wM4bg 
 4WdRb5T490M/nrL7qJ9cpxxtXKZjxYeUTF+zHutjoVkS+VTnJe6knne/WKiMlygoCfnJNkdj/dkr24 
 y43E3wdukCfS93VySXKxBSZ514OJq5UjPOTrQ9LQ9u7LnPRk0d9QYc4IlPllA0gCJ67XW8tNV7tm2o 
 eJK63hH8skm6A2eYzYv9GoV8Pgu63HR4VOL4y5E8Lt+DeGItOgwvGFAt9qdqTWynRpI+K5QaSjNVpi 
 YNrSmXn0BdV27xHx7GPxqyiHEkk717i170QMK3VOL2LO4N7Neo4e+T2+Pif5nKVKfU43POJ3otctso 
 MjNyeCAUituMF/Lz1N3pB46RqEHP3s78ofQs9DH8JKAd62hMZlXhrfFc8o2mo/dsTXxnaOMDCZzbwp 
 /Guzg2iytxvavXz79wvxg6LlU7YovA/p360UXs80Y4894lT4W6UyTqESrqGp4fd5F+4la++VsYghUX 
 1J5H0PlVtAWo9Q91H/k0RVtBgV3c7D5ajy6DfBpMQiDDtQVzPIPsgfflvVAH1QUbLFsPYw90BUYeD0 
 RlHY/hWcvMByZFFx/DD9EQd9bIuVrK7t50Mc/Xa9MVKoXAUXvHlobyeURCBoXgNlZlVV/6CjwAmjAe 
 JOcAHMe/6QGuKytuxJ6iUbfc9zlKhiLq9X62KhCoImVrfV3QQkqgLV3lWwZISc6c4/jyDhcuH3WAjq 
 NOvAV2eAPo+F13F/JbFeAf524sOv3NFDMDbbSG8/BqK3GtPz8NyrhbT1RUDHJyWHnFGZkfvbPtuKEm 
 F8zcoh6H033V9FPe3yQh2V/k2jr7kpuO7d+9m/EFiXNWvXq1Y2aNbGkduOviUfrrnrJkO5sETW4NTq 
 9XmZgVWPO7PaCW/RIp1Vy22H3EXUkUn3lsnDFOQjHeu9Ctpn7RdZX6grBMSTvQZr6/Mqf3/NWrha/Y 
 fM38DrV3ehzalKTMyE62Sq0EqKdvQt+I2sotfwOvXuL8Mp2p6rVU6RJyuF2OeuNuHd0KLDqRASqzdi 
 fNGcbjP+NIj9RVI5H1aZvofq67hXDPbWyW1RFnLz8BptlH7EdN3FgsJC45WZ/pJd3QFpeAKduOln83 
 MHn84z475gmi2oODsTJx+Y12T55jGz8CbYHB0r9BZIOyDZfebcTwJzFJpNTDn6pCdlY9yD6SqDPicv 
 f1KyzUrfpMsL8ipudai/uzZv0mV2eY7wpo4iYvpDxk8WyQ9IYBA2BrKitn9k9Qpt1pxXGUkVrJgbQZ 
 zuphv3PNfbnoRP8WewpcWO83Z/NQLk1KHrlrYqFUqhimwspDBTKDqctXu3KlyqRIJtwsLKa735bGXn 
 Url6qwpJ/rQhsuvyg5R9dO5BRENdtp4984MMa0vsIlny1iY7+qMOpbUos0Lfug1P9BJUDYhOLyiO/j 
 sd8cgav093/TW0SntIVdvGDda+LIEpM2h/Dyv9yFbC9v+Tlx0OuvmCD+yrvO+9WgUHzr7WrdNEqdUL 
 wEBGi2uyKNPMIMdfgUoQnts4RrcR507qXEfvOSliuv2PGv2V7adNc8Z2b3Hy0Ba9851IRRAM9/7ISU 
 on1P1ZBQpLCmUfvEFUnNbtldIQqU3nWSuRgB5WdyFvcWhRMHa7pNriaDytTkhdP7cOhr3qm0hEo7Ds 
 5rhYQOxX7o3qne661KpPnEDHeD+KGuhCOM4plgNg6NLHQKk4rfydeNvsSf5C7A+McXZOetNtbNsjzU 
 zl9Bfh1DH3XRkgjPaW2vKvIerxXSMIeOuH8tzCl27wUKxoxBllLmn+I76n1UDJsq76/JeI3YXWSrhE 
 AXEZLxND3U+iMpt1ogbxO49Xwk2KO4Faw6/p1NL9/iTH52HhGCfnNdrrL4oCg8BmzWudUrknRpiXep 
 6+T38fRHYKn6SFe7EjqeZg3WUs9tHfAofJTWt9tuA1Rdx/5ZlejbbM9+UFE7+wLrLNqsuLSPIytpGo 
 qn0pzvP2e4TLy4NtbuAxff+sO2kVeI7xzha/Xsoheq3YMOlC2H4bLjBQmnuTuhpeqpUdk77RksX//E 
 wOT+LLhzy/+tHe38ml3NltdcvAt2zoIRaOXB1rdhvWMQQ4KFrd3QGBUmKq99+kF1zY67NeFNOAOLu2 
 bZoJkRG2fvT1DmSuW6iEzGNDX1RWN563UtiZNMeGtpyRbL74s1+UdX56nVumztDk3+WhRO5zPSm+eN 
 pj+ZRzd1zcWZydcqwCvL8NLXgv/eFbnO4fHx/L+JfO7HFzdKa/dTQ4t9XnT0vNSqZMsh3vhwhCJUkT 
 nmzl5LOfia9Biu7SuV9eHyd5c8uGgfxMTGToDAyEs3+lGR2Hl1WSb2VMb4oeM2HQI83kX4sGEuK3rm 
 eCLnAnSKNGp6dMOr4yJ/uTmQL7kXPVCbCf1phsI5+IPRgarqLZkgA7fPP6JAFb7PXO5hd9/sZlvm1d 
 vr3W25+ZZEUcL4jtJxyvoryMqyqMrKie7EpPMjk5y6oGPNCNPyrWMMJYEOqPJn8bTXbnLF3B3PORh1 
 7P525XpP99+Q6gI7h3htdHiqbvEfP5aLzpG2EsrjUMji+ZrXex13L9kPR5XV6jZwrjrGlsbYPs5IoG 
 YZW2q/g2GELq3ia3zQIX5G29clcWqFbj9sy8NyOBkosJGruV51RwQM/i5ECd9v2e1o1r03hesaZeO4 
 70N9/DevLq7IxP3mlIIq21op0yZvuQN4VTcvjb0Q+t9nXXtuXnwQ+ee7WFMqqO+zavZKjMGNDHNtv5 
 dGL4U5JZPqpyK6ajqjB+iPBxf0szeckG7gg/Jt9ayomxPl6twOW0zPcjAk+QUl2XrWBn7m9yIz4p6f 
 i9n1ChkrHBrZoNvi0v+/AjggUn9tIjl8vy6CiNHnR7JEwPKWSscHd4x0cwXDvypKTVkhl7vapckpEt 
 DE92hIb+FY9G9IV5tVpB833rW1MyYVsROJPuKabjn73u+OHV257imj7hqNGl0I9c1WzvCL94MvRER3 
 mq3Jkegm9iMaw7S7jCv3d/7rR0EdImQyx6Jwa8xaAzbCre1Dxuf3ZynU7X9Nqq9LcWOS4nbT9XzZgL 
 V4A9B9++gfP01ifdySsf4KfmkdaZfgbVL/hplm757ER1ep152/zV2FuD+tD5sZz3SErFsfa+uPBhSB 
 qlpjJl8GQ5xkxrybKjZl0zavbli3selm/ZEjedHSNu7g0PSO4S9f+wE2O5COqfrY3RmQ+ZiPZkS20m 
 eHCMBSRcgJdevfbyM/lb0uxtnos1o3XSX2Pp1e+lZ3ALmtNnFp1wgXTTMZi2CTEmJkdtIGLGD9e90J 
 Fc6PiOwTfFHTZeZ4AeV+En1Kp6QhM2a3vxMymXtVQsbtXa3WbwjoOxczhraQs3X8I4Y+LvJwdvo+bC 
 eU71o+OF6on7ly8wkMwl6DNC21J0I+HdAu9Xsvz/HmjByBer3AqsLTfqVerexm8wtf7wF+ZEE4iXIu 
 vYYkQc4Lx7V8QuVnmwx3VXP8E1zm/PlKnXlTeXGrwFiVHnh2WJoj34NLHoJ14BkdxhlfCtmVyV34G7 
 3rVOvjj1zp+ZmgG2Yzn7IpTRwbBsNz0ywArogA+V99iev1+G0r1jsqL6udzrXV1sMxPN6x6fWXSPhy 
 0cy94ktlB98ObM01DMGMrda3IDXuIRI7vTtN9ut5ypRGuUc2wXuC43XU+Ev71WO415Pd7N2kwZ1ZV+ 
 a2HMxqGRfdZygHeSzOGWoRR8v7A15rM6PhjC+Hr8Rc1lvDK+6DVmYqKqjzmYwHz4EQxtZQshC12x8Q 
 Nz2He5OFKwxW8L209hFw3t0oFE6dmSsPRllWNZK9NsBaTm5Z7FL90hRxtxJu8EwswalV9hrf6qoUXX 
 WpMj7rIdd76I3neabAPtC27Oj6bPGjmqDrfFBi3+rozb7hqfTsvJebDptroYEl4N4xROX7U3W9XwI5 
 96Vec9nmU6WzyntjMmVh1qXHVdkMyPfqOalOjDqLUinmD+JPESgRTBWh25v54QzHTrgSm62HoNu7wS 
 n0ms/wr7u7Yr43Npo6onCM54dbPLyWz/2C5WclKE+ISrn1sjs2kfcg/zkvHj2l8dqwQduZ9o8b7WAn 
 b4/qW89DeTaiq/h/gOwf+uMrdVX3PZGJ0c6NSROmq6+zWK+WnR7XFYFTz3uMUAUAH8MOUlb1sZyZtV 
 vIrOL/UdeBSXf9YzznxhQV9o4iO0L69QR8smt5Z3qZrf36bJbidjgBsl/rdAZ3x+zCvRZDYFJEzRYD 
 SDMt12tXc6TMTFaLiWm1vqKXHnmgDInwxoxguXuhc8kZ0r9xFe2r+hPVsDO6fjOcNonScqo03fUjBk 
 bg6Q4zcjwj62/zzt3yCqVKrTZfeyLTY1gUKuthc1WbLadDCxnADuzhpDF/04Hxr4E92rMnqTioXZme 
 utRrUwTSwmcTN40QoGZKFx1iRY3nGIPpzVHJ5oWHZCHt39D5fsQ1aenDycvG/TJ80biIRDxb3XMH+o 
 5/qGLJZDqT5Q/D9BZ4ZH3CbtW4E5jtB30rdbwSlPDG7a846BIaojk+kmtreWmfXvv4sFTna63ZLP5A 
 UfbWyupsS49rBy8d8+VHmTNiyP+PXcvi7QxnNXzzq91mK+s0fVzAZFLUH1JPICJHrYf9LdTifaDXaN 
 KruySUNa6jV4m9ONasLtCapUTIYdBM2C5wNvEmya4GtmgNCW3deQVbIXvbsbiTJlWNMspwgkA2oUir 
 sdHX6TYlmEHi9GYaAtiVbEezYJiL99TOUJEXmF2X7h3GheDzap5hPsM3TDrRBkEwBZu5HTJSNvzL3x 
 M+2x19GJAr4l4SdepJuOf4cRN6UiEszbc60DW2yq0LUQezwe8fb9vMbPTNABPIG13XJmOqrq20lnkV 
 j0u8TaDFVsgEZJX3TxiI28DSm9t0+teA8LS0U2LaF61166B+1TZzRqhSZaFC54gkN9X7O6w3SST5gt 
 Dp4d52r7+Ceiov5dCYxHjz+1r4O/kXLC+7LTUY39YTRSC9xsPdPY0ma57AHv122itE8Xf4+6b/9HfQ 
 nYhuzkZdPrbWN8sTR1se7VS/lDuKKvemapTbSj8mFpnpWkJENxYnEasrE+kqIZsNuvMLKG75/SGHgQ 
 7hpNBFqT+RR0ZJ67so90Jos1HU4E/0D4zVgFwenIW+HzR4Cxb2NjH8lJU3uEj7+E6s/9SfJKeor4SW 
 A3YuXmdjv2CkZY+0WL1/Fxva9QOseZgH7n09tStLqx0wTydzwzLiAf+y9lVo4HyLYzKKy20kyaNXsN 
 ttAt9bZ12h9vu/Zg01AWh8LxqVNr7XjRBJ1yYDxtHetvcx0V6VujJF3kE8nBVGy3PI/fw1VBBpAjyC 
 h0RDhW1kb5dbjWgrl9O0+hR4wc1r3RS0T/EIphyQpbh7PNBnEBSNN7WJNjh54teW3QcT4AhE38V78E 
 zp75v+Gk+zr2bfKnJJ1IUd+mvZ1Wtz0wCj958U2sZGlcVP7/lk4cbeJM01mdp1ROpa9i6N8pwObZFC 
 5ib1aBze/Twa4LUhzdLheRyMBnUSYd0aYqS0A1SbK1yAv+9cGVRnSexxYH+sNnPGzu4xYUT0XmEftJ 
 enrZKqyfShJrPp4d7pxenYhFp4zSrxZxuZ/3Qx5Bedzn2niycmG3xHLK427aw+xepV99AUVv9iaZCs 
 cUGQ+nzZ/Zg5jz5yHyerd4OKDHfACSmv5Cbex2aZo+7aJ050oOEP6Yxr/0RUyFW3KMiojTen91lYyM 
 oAsw1RITOl82xNA4b71CrHrS9c58vvtQbTcGmFgZyXAdyumYXC7LR86smHjj1lzwU8TJNDSLdQThIB 
 o66qc/5OGO5ikPem97r0bXYd4t7f8BCq+FvdT4p8p2FAvOOjnR7bQPH6BTPXfMFiOZI/26TnerjEQr 
 VTFFfAq6p/0Eu8e6evB8APa/8oMcnxsO+NE8G8ZA2ONgiLZPaKQvxBVFkaIWdN65t6E6tmePTesfjV 
 bg6GYLM4BNeLrSXvo6XuZYUs7P5NcC8j3FZgJR21Cqq41EfpPDxnimP6z0xiU8jxpw4jAELt7vKRHG 
 V/E4cZc4xRxRGNo8H2pgMtk77I17G2l7JDcQABMkCt2GstGHs4L9lIttANahTUhUCvOzNBe+dDqtdb 
 bAqr5tt0k41QNlEZ7fH+ZqSA+1pbXvdg4rhiz2+pJcuTYD8BFD/0uCYWY98I6yJ71GJHw96ZWLH9L0 
 VOOjM3DNOvKV2zPjZPTaW3TXVJEhmtZ83omnbkz80/AcT4xdM09p4yc80Up1seTKhxX2IeO+muAJLX 
 Bh49hUMwxZkzufRjgGk7nrQsUVhYwgvuINRs53xF0nHyrdQxtTh+MCTvx2J+3u0S4YhS82NJdhrJX8 
 uDlx7zPPZvzCtt93tYKdz71hH1/VXfJTj0SeV3uk8z37Gx9uH4Nfbnaq1vSEdPfjxd1D49px2EfhJr 
 ge8UxLl0mNu6ChlwVmvmxdcRs3nj6mwQ6kVrNnMlucRwm19qPNhkPJkeWn1tC5tjOfBb3RmZ/wplac 
 zLqs7xX74GrnsAgjq+/ohz480vgln/Wta6w7EgEEqTNKRPkkBrvJ80Jj8rozHkuwY/Do3ah1GDTOiV 
 o/1YAUV15XDLYmKmv+QuLSlxoJVLsX1AXoENv/NGtX0JmL8k3o8z42R6hQ/pJ5V5pi+zX2vQ/cP5UE 
 PmRw2K1pdrz9uP+o5uSt64gp12bzez0/sj+w2aw/eMdR+ObaUTU10n9O7sNw8H8y58fp9fzu5hhn4S 
 JRZ6O21m+JFQMH3B++4O9ByetbkLq19o3kJJgBaLd83MwDbHf4wvOjPvbbpF57rARfw7nLb2Y99tIb 
 CblO6VPf8B+fE6+9h48vzE0mYN1xqt1/NpTi4SkNwUp2quxIPoFlq8tqWWak36zb80DfiLb1vj766M 
 x7EoGhZU6o6uoMVEAamWWdddvs0WjFZQbO48OyEXHXY3ECyn1fwi/F5PqHgPJcaDRbrfYfIXZU6JPL 
 HQxAKCJbcu51fdHiFKA6rg8dVZ2GPCr7elyp94D27nIYJxHwc18gaDbFB2C3ejPmvF37AqzsK2k/F8 
 mg+fHUX+MVc+OirlQfkbHv900bwDV46y3O9Mvkjf8QLwm0wfh+7enPc78An+4R3ltANlBgDceRdpY0 
 O52qjwsCvlswVkovcXQD69l2MJZKw/gX95tQaXmDoNAW7pN08RksrHbumWlFqOjBe3LnevoW+PVBaO 
 fdfPQy0c1eJx3J3OKYa42vNwSgyPlyR+DXsr+O/ZVf1CeN1UVuw2YUq2z+6bGxWF1cp1ci3BLwrcu+ 
 rQ9DXUTrTHGoqNslvCM3nNMRpT/pBy/0/KbkxNrBIygfWY09oa7lUjqfdAzvfR+QEJocrf75r9olf3 
 QlflhbVX07a045oBUGzGkHXewOyzZ5egx50mG3DMKpjYdfhyfVufTzA9uY6eMyg3ww/jp3g+E2yWXq 
 CmhvZmgu0jfnYsvaZiEBgj4eK6carWk/ge9Lez/rFU3/UNt7A78TEnm5U4+1LUUgAMU/6h1uRwv0x+ 
 sqrvdcTpL2j7QRnoJ+Sjq8xvMzMfFgIyZF3G+/JTJhSbnRf0kOEjT77Q/yHypeh7Fv8XO3NmD+pf0+ 
 OFTnuidq62lvUBO1FCWel2Pd8l9nimHK+wtQKn28zoRx/18Th+xpaUpXXybYbDxbJgjlGx9/dnshc1 
 +7XoZjA3GR6uboitkNj+YCwf5342f3F7xiLP7Cfjku6RtzwKL2cFblqAK97Imo8XOL5aPFntsNG5SH 
 9hkAR/s6ZTYfRfqZIUDsEqr3UDYIAh2/qA9b08+/R0uKVLOzfDenfLIwCFpRP1SopkX/QAQs8K1G9e 
 LJ9/0a6YlGZnZ5n+ZbsGzojWcC04n6X1/bVF1QAEl6Qh0WF0rbabC0flFdpMYfYxBZ9mFzhPNHqdJn 
 7orjf+ki8QIIE0fYY1NUwZDQDiTcuy0XjqyyDyuzd+47LI7zPntVB5eeEpnQZj43W0HwcOC1qrPPpf 
 TeFeOni0AD73E/m6dX+YXReqL+ASBry7e/JSp+qPdbTRRZ5Mggjx0WLoN61I4iTfx3kflauNmRiXKB 
 Wk8pvdPKSRi3RGXZZG54JmDDm3YE6qEGt4WjYwfflPg4lyOUmEZuDiodtITTl8h9k91a5Nyrn1mO13 
 9OD4DSLn/vXvRlq8WS5aq1HC+w4otWfJiC2fyej9lOtdgMofqXMYBrUoZ9VSXqZYjWKybKSbGvY4+z 
 rYQtbc8MTTIb9Gf5HPTIu9Pwl/hGQNSnFyMpwFOaShSJMXX0znC9nfQ91TOuUesc7OW9XB1ySrQZfc 
 tNuuXTDJh3e2OKbpf90joxbfqAjsJ3yr5IbYsmptpGaq94UxbqXwTbw+mFkZ2szAyfuuu8ctXEyWnn 
 e8gppzlisHJ7jWgL/2FUDJ9/y5SPZFYdziMq1JUUjdfmmjduu7bJWEQOHCG/68oXf8PsnLXxqgDnfw 
 jSXCq63Dq8+M3b/lBSGWm/rmL2o9N7v9q2sQv1hzPi4yetKn6xcnSiSbGTpPhoI2OrdpEnF6Fzs/Hu 
 uuuIize/nWwuso/Jx0JxcqN/Y+UCBVLVn1bIyULIPOK0cNkI28eu8F2XAaj22KX5hD2Fe5NTjRd1u/ 
 gyxqfmWdGuL9docR+91Z2efp0bLqavbRBkIRLdW8a+f/rBCQFuwfUD1qq+IV76uUPDaAwmBXNqLe3i 
 d4UBrnw/UsYAu+KjOpvBKhkPDQYKyCUEFAKrJee8tPAWr9MZjkdonpc776rtfVCt/EbxhP+fKNDcZR 
 95Mr0zPfK6QBp13j82fYtzdnbDONK5iIke+Z0ze00XmgvWaeUJf75g48u2O7M9IOKggLC5wPC8ScN+ 
 fyxLfU/NYl7b0tKAYq4Fqj/QpVIZNgBDmx4VV53Sie5M9tTWOibniGIAhx2uAOyM+dZ2lKXP4OK1BN 
 OH523VPVJCqlnds/N8XBPZgtb5y8Nr1WyizWnnPGX7I69frTx/M4sIfGa3Xbm79VeK+57HO8LC16nv 
 vNMTO9f3tzHecoRTd8Mt19d311kR5WerA6cjuhvr9Q6/Y6eJxwN5eb9emH5l9qef9hPCKzQNp9pBK5 
 e8o18FfHyjfgZdUX1uLG3ba6xbRasfjlmNlwUR7F2DjF/Ichn/NG7hrhMnXuAc7Ujga4z0uZf64wfj 
 bimoFcDMdTBfGhNql0k7vFsOjY3b/xRJ0VzEGghaunKHe+l5u1rM4RKixbyRO0315LXFdOu93vDEWp 
 r/MKR+7FcMLS9Ww9Zp7TPIvI356+nkFbA7hXwr8ft7r96l36T/FvBxgbujm3XkkBbUuZtDveRcZ+V5 
 u/DnkSv+c4JvlL2Yi2DA/hDyU3l+1jlU5J72DpnKvf5fPCYhNuwJyWFUTbcPszQHqHsfpX7OhmSSVb 
 FK9C60RryvVkeHNdjDm9pjjc7WIBdg7JpHenZP0u7H6LTCzKlPa3up8Lz8LPrnj22TjSDRaewpjfvF 
 or0mypM7N2eHw3H0qnrfW7K12GdCvhA6YyREzAC3eV76ugtqHKcpSIeGMKGVYXQejZu7BfW6xJiacw 
 GG173HZNXDGrSerI/Q81YX6nFppO6B9j09gPFKUHPGroAGm6NzpbOTl3xuMzvXtHyauSZ8DvCK8oS+ 
 ubN5wY8QWSgjYVdgqs2aX4ZbUsurjP65b8RTJFc6ANV2mZwFTu92880mny704EnrlaFrZYycBuoLCA 
 GBltVW9NOdBNczpfvHC85bM51DUU9dfXPtl+6a9Jb/IV6O/Ax/bj4aZ34BbsSf2bIoCrCrTwUd3lV9 
 qayJeglsbv4yziseIFPeH+RseCe8xUrQuNHnN4Bg4NdqLd7Wwamn2q+w9zcNQ2G70arYNoTw9OREKn 
 YCDtaBXFck42mHjCl+iMXzG9htiekGXLGvoFYuOn1BHo+ses7HfaU0qPkyjSrPd+URjZ136L2b3Iua 
 GUPmjs4XC++T9SOcv/0ndzy1m42hzcSiiVynParsHdUbH5c0jJmQNrO27e9AUGqdFfO703JewK9zfw 
 ilfpsB/L5WuRcAXnV+L4H5/hRGDrfWi2rjcHu/Ie/8r8IoPVDaTbXV8X5P7t8X5vbATB70DCaREuX0 
 Qx+jR7JV/8eXZrql9Rnt6rjVi6meu072hZejU5gOpGG/YXpz1E0lcMOc0VHjABgUhynU68sz5pndcF 
 krjbg4Xxq1tEb0tdHh0X55w+kytw6q57Y+3hwkr30f4vpP2oGdIdXy+pp+kD0CWMxXdYH3dI6+7jaY 
 hSfFoYj37tdn/MnNXRZyciKFBOuxucg9sW53VSMcVKmabJj/mIjYSL3q1sLF9fbbrqOStZ1ZYZS/Dn 
 0rteh0olmrl1hncLY/DOu4ic7MYLBTLL/LpH1p3qaO5mRl1Wpnvk7hVXtJBug15eTVcPvY50q1nGXs 
 hPnNl9DCVU3CFno2dXDyq4aI+BWUNLoXd4TidmPyvWG/qwQa5GN0/dcM57NSSw/suAivGqRrkM/+CL 
 u78Zsvp73XZn2rgj3h6ISuhvHNx69VJu/4uC4EfTHblYwoJm/4Xm+3p+nyEuAzk0uubv27qPhfrcv3 
 w8Pd6ZjoWhgaH+8jfPYcVyO8BStaf9Y8We6jlcrHtLOeNOV785Zu84Z77fsjwzSFGkDfYAVpb4gnB3 
 YBew4z82oon6T4ZexkOVQ4Cp32wVRxiRb2s5HVzf68tgt1n5A+Hvi7OgtNhUJfCRf9lytNBhYupa2u 
 K1FEeQC2uEKqTtGlaXBq9JUKNAvXyWqtE97NJSsumpdNV8J8y9Ggewe7MdZjmbvlnkaSD2b8/yDkKj 
 RXR+WXgRwNltXHt7ei5hf6ZXAo27bu4G+LiiQl39+R1fp49/HKucjQ3upXi36lYpQS2P1gvVsXhbiH 
 UVrWg2xe4LK9UqhXhOnt9T5zM6rXeM3+Lz6eEvA/oxR6hzcmRZCr68aa7L5/Z3YrqYceA28+xU+eK+ 
 Ss6QH7+trSsKPHOpGVMFiHPbyvdYDgl2UdCPIKDL45Rc9veW8oNacg9CAeTY8M8/2WV0+p4t2Hwgm0 
 EY6J0D0T8p5Ahx7dfYn8IoHP31trvhHAxde9+jF4IxKJ/vPzsTY+SuiZ37SYFW0Py3Dzkuz91LvA/+ 
 ucVNdCPD/VP8tu19iASbxNaFSy+qX9wNPsEiZUBOjHce6JFDafRTFrRc/Hqq9x2MDStjNVOAKGMLK9 
 xO4ziRz9EPKlXLkNzMBTSJ8p134nFl7/WNul/5WrCPa9l/y1odGXiXmVsRRSr+diXGta6Bx5K6JdNh 
 s1IWvnVPjbXongBHtp3Ar6xAlNF/6owmKVOUDdWo2v73V/cyVBKrx8Qe6tpOBpRDUsoB3SyQ8l39cp 
 fg3iMAuXlweECk7XlrESm+m+PM8+K256n3JFF9xqQv46SHIs1irx9OtlhklvcFagKRXedc9fc+Wl1r 
 Xfewx+RBxZHuAFCfM4eUnN5auOMSt5xpj12hmN+Z/eWq89iOo6zZs1QQNibOfCJdWjh8Y4aEhMNzKt 
 Zm6XldTtM+hSKNd6kMusKRR2Jjb21DK5B4bZyAAXqOrs/1Hz9vYDRXq7EMiyWz0NXqyn3jwM+zW/KN 
 d7827joEelmVxeq3MbhD5444/VIctvOR7xCc6C1lHbbNtoYHb3rdtKDGl5PhxFrcjRNY25/ZicZ+MT 
 aJwU4ZhTgJnBVP3VoAH/e4wO0Hr/3j09ZEauCQnTfvWtma+3WwW7I2dLQaMjqHAEj2E7SsizlW7kiR 
 cB/5dVlow+r4n17ZZGoMfD2S9ABqWVijWDubYGS5T8SZkbn6fr2gN5If7r1fVPneis2Ctu4uPgGddi 
 89fM1p4WXsPcXA61Q5hxKtuLqFfE1EVGs670S4cW6z35vNxxk1OGBwQogbSyBh7r9Cq27HG3XNykJW 
 oe1TInT2ZhrN7+y8/o7njX3rGRgsquqN6KFNSHN8M/jywHd+l8VlMIk4Ac91Y9+OEbWO8Mmgzptsns 
 /p163m2zpghwy4sQaFSF+PuoV5o/c4u8TuD1LHNkATZdS+THzG9+5tjzFVi4/vmJgvestBQimls/H/ 
 ctOn3zBVk3rMJ3+qCloaq+J2Dve7ISqP4ckteibr1zPYrDWkVxueTJbk9PlDZib74DXReFyBoaowJP 
 VqxnxQZv0kAP6gn1vAWwq6xZyhjrpkNoHq/VP9cs6eNwBgk7xEnfbRQBs146fyX526EVc7Hzbz63t6 
 9+0cT2InLNkAORCnd3vxm98Z7+ngw/aQ1JlNuNWF5KI6meTLXpGuz+OQTGasExhTvxVvyiM1fbuVpM 
 gCfHu9ku3X5QlM9UkNdQ/mgk8nNJier67ZMX3J5zQRmb+mx2xFowaGVLy1NdGw8eASA5neiZlizqLj 
 uLF62cC9vgW0XX+vVfB7bXGfscyPxyMWO/Y7KuXYxN+U55yXd22jXXlsDZ7ua6c1i9tdp71ufo25Ut 
 cf0nSCK2RSY4h/hviy0PzMLWHSTNv9mpTv6vc38m+683/zJu/hOFNiQKvmsaw2zlV7f797lCtyZvMK 
 /yk0qK/5FuaLp9t7QOwE+YVvYVV4G3Z0p2gu5UeIK0pVt8NTT47J+suR27wCx3Wgy9EBZOWVaHqCz3 
 Z1xt4fFBXXBSR9gV6rEalqqvy6jn+LMVUa4gtUWFxO/k9aqo/Z2rn3uancB7A9KcbIULNKg7I1eBmd 
 05nYO/T+CwXiYxe2kkKiny1UHGxTRdwNotazjG3v6r02sbgp/Eulfr8MtyCKNwVOiu2XqPnwXEHoV1 
 QHcH205ZP56gRpfr8VDGZy7f5TJrtRdet1h5CEGUXcu+jSrwmcws41SugVb6LalE68/hnx314qNLWc 
 2C7x71Mj6qtcpaUt/O9Tdg1dG5sGtzt+Vldo9+5MpKg628GprGctzYkRlZalW11/ho+uyrTcuerO7L 
 RQacmDhtoRSuO2TMcJR+4Lo5PZ76ZCQEX3evie7Kmucuwmq+k9XIiZ7fa6z1SYHbcDv4q/3ZdNWZLB 
 sGt5yWfLmmvR3zBPqucgRGRQQ2oW05Ps/6LyfundeN6l/j9YNHiYov/A3LStS/dotfAtr8Aib+oai6 
 /y7ms4cWbLooWXGdnRjSmmU3Yf8TjjLhJTOvXm6GnFsLnYNkREr9CoD+IbTZLy3WuaVsU6FKhMDxS+ 
 z//0peF/iP6Rrtz3363FvuyAj+2jeDf/c5HLH1vBJ240ycRio9yozaff+0rgzTeQ//8C+VZfCbBjq9 
 0zqWRN5mzrubLIyunBxQ5D8JTifoJfdnSQYt4vmnWqvxBp7+KpkfGXT8ptI+GFx0Gnuf+H7A3BbJsg 
 lIJbdtZHn76VA+Ega7zJSh/I7SlbuRB2n4x6NlbXsPXj3QmrE9rrQQPEGeotWBjNNnJ66/gFo3FlLh 
 GeTCaANvTKPSq5WoS9fc0fQdXinTLQk5dYJ3b7V3Ak+RuPlmoCuCf/M2+9hhDFFNoXVr4Jl2pX7e11 
 GvdxuhSc2PuvZtKui8jd7VSG2s/NleRrDLAqefxjtFiDI79URsffB0G+GsYls8HeqOpvT4z5cM28HS 
 +qq7tZF9NwesMfuzv5aq/u1uqdGshgI3L7/MK7BOdRTx5p+JMEduHVtvuQfNJsXcJrKrQ6R/+D8R+G 
 a0+st1udBMA7ghE8sx3LGyMb7vynDU3zShl1sTo6jTtU7TtpOBr06qNPNKWht3z985hAu9TKDV+nnF 
 z1sbRBYrHz4Co7ZBXLZrjbTicdOeretM4CqSnVolxhTWQR0V4tsdpAOwGT3A05NHhXzzYQcvrY90cE 
 pMckMm5pXw/eeE0A6YZ3VqHEcKS+TJfaJX57TTn8ESFtKR2xro+4lCLFtHoD6sy4BJOsaOVtDV65Gg 
 LAM5OQmZFgkFQhL3tyeMia95Ba+lVnM3UO4deweiShNgqkBMk7fxwETeajNCpqNjaK0nddMV7ltB2x 
 2oNqWporg4jn/CkS4IQQb75zj6FDzuHT6e3KQpvtDrYmSEsecKetRQ1a9mcOBzfR4sFK/Wjm0Cp59+ 
 B7MyRcaZ6pdq15u8PMDFdH2ybTONrdxYSevZP4Hl8J5DBzv+OIDeLsxZM3ATi5erkkpkxu+80qT6TH 
 vQbttrx7hBWCLf5HExO0vfmnLPtBaNrxtU6ekve2oVayUR9aBC2+h2nmDqaEezr8e/6Oh8PQcSfqvv 
 PyEaFJTIHjMc67gFRjie9qpW5LTwY849Ba6v+FccKWW3Xs2KEYkdtorwsN9GWaDiluGRvEJ1bv2bfv 
 qvz65GPtpMBvL6fjC107rmNdWNdnQ3I9Q2+TMk2Uhl0+pen1nRCcDsDagvxAznAgX/3cw+7tbab86k 
 YQogxnsZ4zfnNlw+7B9Zeg393aBQNUkrYxqI7Wx5mwwpa9rO/LdV6X4DUQLTHnQh0/pcb8IEwf6eAx 
 i0Xt04rC9bpdkmK9Bzi9Y+NVKGafHgGb/t5NVyl4uSbdWWPmA5SKVwNnXGv7sVBxnxDW0zo90hc3Wv 
 VV/14ugZsIz8oTV6+3Ie+PMYMvG8a++jANIhduZ/pkPOqSjPnV5vmBq7STasx/eLMdC8AT4h0zUgPf 
 mKHmFadSg/FIpLu+XPtVdtc67O69xe9ILAWzFfzkWwQZRwzn0ybGnnvEakTX4fay9Ivp9lhZ2F2I+0 
 +vMVhSPdmUP1bs+Hc/8jhodo2wN8ea//VQ7QXFvVnOZV255pjgWsGvV5OXCRV/zSsyCVEFgsuB766E 
 2hbaJMNzGZvFn3n6+aB3rjnCmLx9ckiU9RHVUJ9CQjkYHrF5o933ZWzp/0jtn79ddJFZWGypNTMXzl 
 /Oc0X3G53y3bfohaJY7f+0B6PBw6v3UP7/Lcf9FWjbvdpeBVEQllWmZ81HekkH1v4jzm3ckWfM7sxQ 
 99eC2rWZSqDtUiOlytLv8KVT4Uetbl5NLc+k2dvP6ml74ez/IIrvz4jLrMKAM2oAXe5koP2WtT2n6N 
 eIHJKPvrVqnjcFYf381lMziCgadZN2RoYdYVwlrdN9zcejNKG7bAObBSsq7ckr3+Ax+GKxv93OpYHc 
 A+LHV//zvXYAx/pcSQ12JCXtWtKcGb9yW154kP0r9CrJJaO5NanE2TItmPKHlmL4SvhUPO1o3WSPrr 
 uOxlW92HXNQIa6R+qj1Zmpwr0GiQz6/ol9MHgrQiV/3fr4KbcrMBvu78D+gBOHlc/tDbpAofpWTm3I 
 wP9D1Xn+nwg33b9v6VpM2jMKNoNZZMoIlFJL1JJRJGQyuZvf37neV33PPf92kyjHN+1PsdM1jrsSaD 
 51Qlcqa83bfWzk6/X4wcqLtn28KfU9qWBVy/r91NyJV6c3rS2X3rj+AAs9lL+qOhmaT+XfxdUwDWZ7 
 hnmVOzXVIRfkutIjglmt06WMdLy/ojoszleQetyUg4V+zga5AWeItK9L7aFVa7wrxv2N1FRrydWjWe 
 jjbTu5QqgEkGmQiZdbGOcWE6GHpt4/hSlueFwsRK2WyqQNoQLLGRMvhhkr31u2XDBoX30ManMq9Qm4 
 XouUXQCzdpz82DkC9+z/y1qzUK8/d72C+zN6vT4dpY/PO7Io9j13g1id9mkVcRDVU00d9Llcky6yXn 
 VVL5XokoO51Rnr2/J/sIBKu711t68ifReMTGAWYmb6YUNdFHW28kymvqMNBjd2nX8YEe/eggK70J0m 
 6qdTf7WP66Jw3fuUp+2tsev+jTVxiN1kSMYr1fgx0Pfg3mvWxUoCXuH7whU7BEw7zNVrC6QM2dhFnI 
 lr75KYjhvvE7+60PE5qT8u/ThY8w2Uiwcq50/+Nk18tevZwX9U9ffce5QfwsO4pOgYsZb3TlkSmEYL 
 nCFQuem8e6ZnC8QQr8+13Wip/1TuHeaL5rVLcvHg/Cunl53uT6vqh29PyENYGpCa2jHdEIDesw6bIJ 
 ToFFhwhYtrxeRY3/H8hPrh+PfHP6m5PxR22U3f9foV3q0l6OPwSUaQ2PzTQRM/ZYst+Qy144btxWeW 
 AMjX2i0LAfayqMgRXBW7f2ae5SLI8WzYXsiw3dtM7aPbWD+1WsC+NAamkzwtfV11F2DihK/CHkyG7y 
 EQ/ts5aPlT+u+wlnt+gHX2U+Tfx24NoqGf7p7TozRH6OHNxZ6v11vPg3jfzOxzNfR/MX3jTrdmut54 
 YA0sjismflCalGFZLXQB1oDnwDc+nTtYhf2KpVJE5i8Uw7rrMUGxeJti7mqoRrJv3lDg9iCvNCjBo0 
 BOAlZFDarsd99szn3qSO/e98kezHIGS+SK1m6pdqPikY+9LJx7NW+XdGh4f4jxDQfbS4zfpYPk63dr 
 5Pj3ZFri2rTAASm3lNQwMKlaVur/q6xsdlfNV2lsqGSU70rboqSyjVQpS8SRQAx3c2IGJ1qI7AEtoE 
 46AujwhXseT6X6PsTGfCCOClBbgbyET4YAEMPjVBteIC61UQMuzHULLpSfTZZPBMqLky5jjPx5DYOP 
 WNWKcdS38Q/gzJtu8t3HG4JO4/7U7Pb9NL9+d7/FosAmKDveDx5/j7SoQnXtNaiRL2tplfVk37v0P0 
 qh/oX8vXmwDTsyIGuu+sN+oGmRjBCt1VoZs9/R7PaB+909oqXan3ShUqdGhpetEYaU/Z09cRo+tGMs 
 3O1D+LVTadh8piPWydxe78EF9nsWMH7BZomsLZG+OnBU8ylHww+a++4tNZjSNnfR/WY6Qnp4j01lKS 
 1uCz20KJoOrf5UWxsmozAptWuNnvQZEcTk/4zIByhwaOagVStQ8/z13zFP1WT94K+OwBiZpEWfwgDH 
 DhBCZ8G2PDRfObXti7QITeplT4r1yrKoLqVf7JNgskz3Z01XqjPnpPVR6vdr8QnWNgP9Y8z2aKVb8K 
 21H8S1P31fOfb/P7pHXXmvQtnlfb7/Ae+skOmJkz/3RVpoayKGcL4MjcIFRm7v5sONNntpzee97Sts 
 t03ng3U3W2cEaMIzZ/WmfM8ElQxZUPeLM7shuhwfPM6ne2IA/LOO61t6Unnw5lN6eQILeQ0bGaWUNc 
 696sedbnN1SwiMPCHJsutu/SV1JAd0URYg0y71CJ+vu+jL0foO5ZYn9rjaaenYOYpmHHetQWxl+Hsv 
 oqHQ+I7vM7Ks1CF42P5zEh88hxCJ9mAAnJOXHtGJ4SAe+1R3wb3xgRsVMiFU0tl6sSGWViuoJvY+nu 
 OvqDwamvU7qyz3u7EdWKuNEb9fmeHLzV51BTKlXMqoKW4mrRfQsfXv1InvxCpt24+gNqhih0nCb7kz 
 hBJLZtfPoUvrBiJBmes679uGtArBiKe8HU/vdqlJOp+jYxeTfa8LIdlUYH8VLqy9+OvnEmzXe5Js9Y 
 CTLCof7Nxo7OTR6rytPIWcnRK/yFshzPZ1b8Ypek6xAC7Z4jsV7sqVSN+bINYx9946L322aprjG5gv 
 aW1anaWMVufOEHn+kPoZPNkddiPuNP6PvMmdkuKkO7ugNYdp+pZzdm81V7AOD5GMp3UeX0D+uiQba0 
 bfVN4UzJIPft+a32k3SUR/JLrt69eb0u/VT7O7vQ/cVgwAj2n2KblP+7Gpt0TZvn038JBo1sfG/tHh 
 bEefSYIz/3xNGOEdtS3l9DrhzVTfpmeVqbBnA5clVx68HnEsmEVhmr3VvhcAOWGQ7hrPZGgdyuOYT+ 
 ZaM2D2tuG9TaDhPbL7fpEOo2gHxDeJ4Rc38XLgDlHj5fZ+MUFeEXAkoQDhkxW9xQx8z91vTa+q7uwe 
 kn1ahMTxLWkdYcY56gLKLbm7+4fUEcNB54beLhcZB1QaGa2uv3DKW1fodUm9H1sJQVr9LbsJw3PIot 
 5zBwZWvWuIU2wTcgOsiFLNmfpsD9T9hZenAFbUsVeTL2uLw8SQKAQEWNfDKADWrmBT+HPkH+NwsDya 
 Awn7vkh/8jJdyvsvS72+0QMBO5rnRaL9TREmfxi9t2eXg+1HCCXl2prhaQZPC60jVgOvWpKuX3VH8T 
 HoVkeJE6ooeR5w8WbDjpBidHF6c/vP9g03D0GD1qvlhxg71mcQ6nEnpqbzgAUO1xf6K87w+w8hkv3M 
 EfbKFyNdnq184dmZ9abppCYgGe1cv8z8IUPcTQexxdTzW4Qls2XUBmnR7R++J1nJL1uPNWJ7K6stzp 
 d66eRWLcQyNtJ5b7JPMNxkzHBVaEvkn9eEJI6CH3iBvOqRoM63FcnzPk0uxJkeEehnQrhZ27z7BA5f 
 +gxvRhRmhl3/WgaqciOjOyyWfawUdONT66sCoPOa4Ip/V1rnX3zjIKud8Dpmwk/m1yJQavz8wdhl08 
 nwFqrg88M3N7eCm9qkzuyPaGCVN1I7uwyq3eFFpUJjYq58d6uHy/8mHMdIYVnrS5cXWGL2Za48Sn9b 
 dfv3zyQhaYYbVMmh/HZ3louaLzA/GkqPlv1MpMWYBgSsQcdJQ0blBuqPpVng/W1VpEKcaB1xsE47OL 
 Nebs56DUgoyZWGpFazarS+TfBXmuz2n4X+LR01uZM33P3ld6O8Pw6GShcFcqB705D5206KFBboa7i2 
 Z/+2zXYLeE0xqhPW53nDaV394bx8S5mY6VRQvw38/fH1uNMrk9DLvcPDMDfy/92DaatKMjRP/JMC8L 
 TXftoFvkD7iPDzSHShzraL6FOhVzZvRgue/3MHoMLoq9/mZ5OLraVi2vt0LF4kRpe5c269rhygz/kf 
 fD+v0lYIXohXL22280ZuppJZ8q8rW7GWfRHrdXF7q1BfaAM/fG4pcPj1GgsyCG8CJFz/0uFD2J8kwj 
 ytkRr6mWqAOpla4BPk+hEifjq78DVaFqbngLHq5T/k4R1+2yc8Xg5CBFw742frSfw+BBIDX2K6x4GX 
 gRrAtGLaJctRjy93T7J9SRj6nuCOeb3EyC5iPJxmg1N++2GG2ElCetnNNxsLsHyYjoQNzLFfOPwers 
 Al1IE2wBMyDO3lGvSaw/0autt5KmAJGX3xhUYQV+43zJWvq4GzAaQHlzU9oBhThvLWkWuD2iEv9XZD 
 gbEvtOyHsAbo+RPRei25PnLCL37i68Jo8UauqhjJrOBLg2vPkf+mYLbStL3I3RYR3avd/9k90RN/pt 
 r6jLg8v4mhkUefgOkevjTiOzQ3cE5VdWrdd0++6vEza7Xot8GS+ZwMSvTNfrbJc/WQPrD1396To9ye 
 9Inb/thMmrUFg2+Fq8KdzuSH+xJ2K4f7zvwkY10L7vkZbD1l5+b+UfLQVtbUHwQ6P3sFDerbefuPWr 
 fHjwprQBcZuAh4l37mp9W6yfx+VhT2n5d6l3aAUwiOkSb86V3mGw7xyEMqs6ibY7wG5XQ9+Zm2yYrK 
 UWNmaqFvKnT3SjQhpUh1L81gx35kVz/V83g6r5PVBoZ+/5qZS7g4fzxbScg1wnwvh6+vq8JWxXnp0U 
 Bt5RBO+Mw4YkvwFPB5BO6LcjsjzjdGviEHi/3/w3BYn1+fxk/RQIfxL+nnc/6i/4PBd6yUfL/DcGiB 
 Nm7jnsDEt1QhHUvPdXH1dbe8I+jFK9yArSk2JepOb4oDTfMPssKfgBX+3B6utZn90et3QEjp3g1AMm 
 en+TT4ogpO+DdPz8Y5NW4CUd1QmYdxkmK37VqSls62++Y3DuePuopsm9L3Zy/C16o0CeR/yOv7yDx4 
 lgWmLyr7wiqapEMJkGsMW7Te1s+DrA+nxTsUCzsxeYycNPYRpD9+KMP1OWqXVa2tbyOfGS9jI+YM8k 
 Gpxqh917Dhv87dpPxuHm26163VKaf5Q3mlI1xIEdsiJjqx5kRH9LwSS3ennGcjVi+KcXt7FYbdCpHY 
 QwozthPxV46pH7jZrh1x8Nx581mn4hTRnfxamMT+Nztj4a3eLRTyWewhfzRsesBJTZ5vtx1xgE1YKw 
 PstscandOav62Z0T2ao5yUHR57fgW9NV0sO8PGnswGkpSm8RqDQAkOb0hglRiJMcE290uEXMCN/+EY 
 IFVwuoj1DmZKK/bbrt9wOddcr+Yyvb1no2Cf0Owei6uzTqmPPuKXHNOo0IXR9DGvEu9d7eNmd8f8fn 
 fEKx2Gr/Lf0OwrFOXwP4TgnVeA3LF2BVbeJaJ5L8hWIWxmq47+m3ZfXu33q98emTx1EeTLtbuVKGDK 
 AO5zl4igZUv68RY46QQH9rjzQrZU/Zs2wmF7q54+f/WDC6fwQVum1R31XzMPW07gGXtLE+g1qeP3l/ 
 9Mrqi8pJ9KC0sCtbLvJ7fvb0xibTqobN/69YnF5TzIHAOxuP4TFRtEfbhbYYFYAGLJe6N57siPow72 
 fSorWvvxnjH7wOWFs5eRrVQGmzX9x1kNT+d8h3yw6+7U2s04Vh9d//d+X1yIEuqbgyXfiL42gNpTiQ 
 55ua+ub+T7/we9u4TfV+cCPw7Zsb7ivKrEQQlm9G+gqzW45clEMZMDA+zGvdlR9+4KGZa+E+T2ORYd 
 2YqazYK/f5PCBYClDYBCXLnvsgKaTRgHNI03vBMmdj1P2WR4TMcXKrNHitoGcZ40oC5nha3D1/tNjj 
 t7jNndnJxr+f/hGAFCTmec8FJsTuyNL25/XzPH8WnXReQ2njSUqs8/Tdy93QcZP5zfNnOvXXOAf+GY 
 IFoudpJM2QWnXcj75sp2PAz5uxYSbkFp4XUouVP3FVD5ods9CJMrtf6PyFYDMAeXrWSX7XK7vrRI3N 
 W4JfU4zg57iRqWZ3WyyWQ1N26ewJtnY+keRso2MOBDeLMZuSq3u4O4jMIbXqL1pBCv6+piKksddIoU 
 pRb37a2u/wJ/bojx9m753jr9/23OHSbav1lUql0GXliUm/cgGIt4sTtJrj7a1OJtu+pTs/Pxc9M7wc 
 2guGwUF315ZsqjBlYe3isk9vdJhQ2dxSxJVPe5WVamRmIskusdu5Xap9XN3pZyz2bJDbIYMOWgm7wJ 
 gzBW+DZdYJgg+yf3qUmthdfvzb9cZIsj18NpyEGSSZ+LtVxZQ2zYGs/UJxoft5Pmmn3YxqzRw5EPvi 
 rkrOx2FOO7myVVPv0Oh2sNzsx7t6PXaQ3ocv5qrUsO5/USWqKdX3LMV55Hp+UQe36Y2btLCvrgcHIR 
 fMeRqLVMvT/VTN4Rmf+/9QMVn7VhZ2v/q0ZrC/a31Cpfl5ja4V8gz88OyGX3AT3wwmRJKczjCr0Na0 
 n92qa3HXLmEqe/x3CcMrNqd32wdz3NeEZD/9gR1DUyjMSll/CBpIluJY1s0B3Naed7CKw+uKJwx95G 
 1vaf8C9lvAaPuVcX/U0ePmuikqlVnGNfBrbg4XF7VGsWG4JjeW0tnddwo298ELGxq+ObplR8DSxjiG 
 t7jC3i9kKvYBPHsZNLlZA9JCFwPOeyIgz6POj8m1M5rXGFIc3dgX/YKGgtyq9x6xN2LW2fDlA1asdm 
 9Z+wHJ4TywOE/9r3WrTyR0Wf9ERCPUZXiHwp4qXG6TiD41AS2JnLE1qrdO04Ze/qz66Vk/T8d1P0cp 
 Qrn7z6xA2weftUjC9PzWpr5HmNuVWM0/eIu+0W6NvScaqXSjlv16/96titeA9RPNmGT1u93HlPOduE 
 oJWsBJdvMQgKiZZobY378qzh8mdZn82qZ/GtZoHiLU8mHrGedGQyxdgaVvFXK0eXbUy+rEf9XE1Xk3 
 paftGpfFY1932ahY9P8MVWw8GT2a0X+fL5CjBqIjbGNNcYvOnWVspx53aIBMMbm7rWSPEuHgm9WHY/ 
 Spc5NokP4GFOv1gJHcVTC5klb3OvFyNJudn64verEzX7Etb8SwVegndyimb2uGBm/SOVWo2YcWT1n6 
 Eyjks/ZSK9PaxxZZFA6wUtG5TzvpRPzLjPmLNSm4S9Yed/XraAe+s4/24cdChxlBE7Lnx9ofgoHPvj 
 Z9v7TYBzIlQ6RCNpnFLuoPui1r+JFU79BJJKhQ3fOWoex72J+jFfCLFjrzzfHzPDBsXa9rDGhIOoP7 
 J5uVS3fSP7pQDuV1t+GOaMnZ9Gm/s7ErcqqrKfDR2a7mnop5hf3tdR0BOtLbZ3VJcbq9IzbSO5KF94 
 1+satzkRGXr9xEbvJ2hPk1tNnqus+2dWq5Kck7nndqjdV3cHUhBh79DBffMhWJ6RMa0cPU3OqNbCMJ 
 XrMKczxUfwwqv2Wu3pTtGZ5wpzzdTFUESlaokM0jNxxDd2R+39QjVlcVmnjHsDluZAZ9Po+O3NJY41 
 PHikTXuhCkwa2Te9Wc0yh+TXC63aaNTbs+TY76G2qVq0UfLppn24EXWcHt2TN4mghXTVhcMN0GAJK/ 
 xOGi2SAY04+rgFq/KpBjxTOXY3vBfbVH9vXK5Kt/6/DR9Wu8tfv5Cp3Imfuj2TXtRDE7Hh1XHLuDpk 
 ROiBXBoIeIaAKDs2Me3kOHknoRQn1rXXb7PwdaGxUfliFxDOz/EKfxHOb1HKfuooyk1UM56B/a90JH 
 inDoyBs6fg5uhLlPwFCvHsc09R0f5RxxWqd2fNbnDdBvjL9pb333q+v0cZwhE987enyg9yKl+uSXEZ 
 tCpzaO/Qas2pAUQThnP+110NzYzimGfjw14fQ5UvRo+a976chInl7Cl7o/KdXEsH8JLL9bzAwLNiN+ 
 4t30QK5aZVYTOcgxn/ZPgaf/TNXjCHchJzlnEsGpb74Rh+9EKR7frWqogDUNNgL8f/eOfvVYjTVDaR 
 Rder3g0ccKgbRue7YbIsxLh1mW2bI2ZRov+YmiHJpvapHYBZhvA1D+uxb4jaXfao8ESezTTa4/Z3+x 
 CvH+GydLL005IXHnt+a1o7vS673XHFeiNGlo0fww7Dy4jyGL8IQLRYrCcyTcv6Da03DhWFo1ffNYbs 
 3s2LZd7F3uLdFMtHkvwxDvASLw8ruTfnaLWTF9cxWTHjgx+WNTm1bh/ojwozKWHOVsfJNsd1lrhXjM 
 hdpdOTLlxyGS1vjaf5vlZnrjLP12DYtgExbfO0L0rQ35N6sSNp7MlotvG5nkbwe0JxIfQe1HuNoVCu 
 miIqKR4eD6+oNpqllJYH0IykvtzqJwcFpUELb0eoR5M189e4rab+5NH8cphXKeEqRJtajWklusiigT 
 9p++PQL0+C6CH/2tdLlpL5SaNa2e0J9Cd+QzrxLVqMT9rAw3ja9MphtK9C8zRu58fQ8zH496ko5yxH 
 hZDvnYlLleNH0IxEvti3ll+3r/VkwiOy2QwNzrJadbcbBBwqpjI3I+NijJd/a04tDVkOrclOOam4ZK 
 bha08wmdY0o07szJ1RPaJBMdzp4uDalQJ4cLKgqy8PKJ1v46RnSH2Nr/LsgifPmdD4Is2B99olW4wi 
 uVQZvJ2EDnBw5P/wE5BOSkL6VEHLWo+J9kMDXZaN5vZ3mGllovOY+T3FMjqJY0bnNfnD+Y2Zs9Aa0I 
 u5/3V7KQ9TmamQKDBmdx8pEzvVpE0k+mKfOhvQx/Ah901Z7XLmnQOFHJvjd6PXW2+UyY64r+80bdKW 
 9zs9Vza1DHQzh3n3nmcauPFmiS+f3quf6BgUOinjv0B7ovwPH39805JJE/bt+UwOh4/qnhB/uSizTy 
 L0XbK71Ls1vTqi9XxOsDwY90Hy3P2/Uri5e0fMPTXw/UAtxqPQY8a3dTJ3j7G7U6QbJ7uZQGO1E4tH 
 +JrgUftE+Px1x9DkZyfrFVqUSCyVI24x9ysLNhncIfKrV19QePiV0RPaqdJig169bF7EHbiule6U8G 
 /xMe+UAyHcrKMz2dUJojJnWvUkSVrINxHSdbL5Wv4/pX2q4XgkXnlD6HXLdxxRfDuLHTa8tMrcySNB 
 futzfxG3Wdqp+/UGyUTp5VGrAJg8krgHoNp250S7xB2tMWIeStAd/q09lq9V0LujmAJL/TrhgKX26P 
 0PufP8QYDwf64ucHBe1jZPocdVH6F0/F1+sesWM/NwgWqVKO6RBWveVlZSi/4TvdWp0e5W4kw38im/ 
 hXeB0Lm3AvL5BXJd2b4ayRcRi+HzJejINDX/CNXa7doQXQKrZmdac89W5DE6M5l0ip632Zjjk3/nAV 
 0pp0LD6S8vqGsTFBPWjECu7v9YIhve2+pckLsVbG+rkYw8ankrfrtcakbfNdYUm5PQ04rdqJC53rbX 
 a60bn96/gr7qBhFdqvhvH2qsaSO51mnP3gdZ9sTE1pl94jN8zq00mJ7VkU692Yjalm9jbH+3CDn+X1 
 /2qEb20umTUzf0vyxz5uocEaA1WwfzQ1tcJUXaHWQ3vBz3C8v8H4NzrDT6O+E5GZedDCUEqrrNl+13 
 4614WKqj/4mh9L9nmT0P+FMRfzWBtQaHtnYfKpaUhGKQd+Bd1NnhXfMTJAG/OzKiz0xrsB3h/7W3Po 
 yprq2Q1ZGgP97hQ5rvnmj5bGUzAjxWNteaJlAz0ekZyuV6zd4TYvRnpO7/7xdODnDTeCGrD7VIgYtd 
 9fHuflZoXrfuw9VZoftxHhKUU2NOtU69VFNN7Lz7nXqLqU9WwknxOJq1vo1qOKcc2o7cb+fq20D5pW 
 g1WXzUcXop18S+5P+pmu2SuzkTIac4UbCGxcOt3Xb7gSghdw+EaS4VW6/umS3ah1OkcHFcn5g9vvBV 
 /788mT4ukLsz6DbW3Q3E15KXY7TteAgx2y40z+zibqt07wPKY+Jcvdrla06Iy9rWlr+8HhVtdrL/fj 
 QyLrtzdSpFsvRKhpl6O5ZghRMkg0i1KbNSVilJmaP61E5FSw9yTmCr28ynE0PXZh+73trjm4C6bkSX 
 vcxsW9nz8mHcxW1TBTxDJSB8qVyYPw5So1a3lrI0xoWZeYmYAt0K9HygsMvUsdm58259ttEd/m1NJ8 
 AG77KSj+wn4NGXJ0gFXZ69RpGwTuboA8bpfEkLzRV7/nw+clGhycH3B241khESuhzymBxMZvqufp6T 
 CzIo1bexXZDqH1IQFkFonlkRgJex7hrH6o0T00LsqYH/HarnL5vsE86+Tgcf1pEtb9rHJ9tlDm6dm9 
 6lrDn7Sc/0031vbiPOi/xT8UeUj6kR9zbSHa/aBU/qamgfzDG4ltU3Yw61hYAjHYzudEnTYcPTYu1s 
 Wm/grXLbGLCZD6YV5Gx71glojZ5r7r6PK3xGpMidl5MNvvpVEaDx6AGLe+Hzqkx957VCs5sjj6ij/a 
 K/r1O3rnEatO0vy/VcMIdlwK5HD4Jp/LNzswJM2ePJOPjZdY/prfrZDK4C8XVH/QbEPluwl9kc2BH2 
 DpLxfwJWs9qNaq9pA7xy1WTb6KNzt/8PHtduqWIFM9smG4YFVfobmq4Hh8a6LBzTK4jnTaA5Wr/Fvu 
 HA6es2viyjQbRWrN64zLIveGVNrikQqL0ozrb3D399vxw+BNhCfp9sufborJNmtdiWhusk+0MQ/Fww 
 WOiMjYDGBiv3uASQuEJPmJVDZimO4zLyjrqxuDh++coxZ82XOeYGa+2L/bWkMAV1G1px27tzuXXY4L 
 6lHnbagIE9HHBlxraaqw9xU7620A3og5P/4x/08xeytZtetAPBYww9/xa1GhvARKvPPxstKr0XvPYA 
 IU0HAVwfpsjgvSWwDmdzDrrnrvJFtqxVSwu18cc44vzaXWTl9Mrpr8ic8Jc5hqX60SnQpkhP1yG21L 
 HR8KnfI76UbzT3g7wK8LbAHKDYKKrzuf4cL1BcQvE+xxo4s8UelYD3NkDc2ruB3HQ2Gb8q7qoi9Y3o 
 yYKQ3aWErTtJgREtHmvXm17/WrT2aMOIbLUhfnv6z/9vKYfac5Xb5td+1HTvnSJ/bKKv+nSod8Zh8T 
 AVqivQo7+dlGSXwbQseSpJucaD+l5IMVd4un+G3neC7yxDGbD9WU1Hys3Sqwv2UVKqlRkaUfJNhu+2 
 PLSRUmybfgyUz8z7A3MhuQfTPbG1gBItlOVEod2m6kC0WA8TffHpkTgyH9zmc7L2t1Eem6R8c0Hh2/ 
 2g8rbB4RsPYHvUIEWiC12f+PulCWHz57jCbKnlao3fJzQYlixNu+RaSdS2V1o/z+Xabg1Qr1CnwoAb 
 LTi/egz5XSwazJrCJ3JgcHJYGs150Ex19r+0FKf7PawrvYE5tu9hdW9W7u3b94XTH78rHCjgloITuT 
 t9YmqFtfeA3X3Y+qsOzgKtIMV9v49ZvqLphcb49l6pdmv08TTqWH5V7L31vfVCHZvzr+5TOuXLJr2b 
 eg4B8yY9giCIs57/KcUfze0q2euv22txlVNrP9Z1rF5TXuLWdx7HOdPsqwtkOZIw6uRO3rIs+Hv1Yu 
 SZyQUZ72Tvxu0VWrbZeWUHuBZePnGV5F47IZJ5N1kPxbze2vTd/FHOkyxoTX2p862AoqpMbWWOtrKr 
 /lsvt9fg/fNZLKg8j+VeGNOiaRHeoc+2X5HHw7Yv2lM4Wfqrsv26Zhl1XK4SF5z/PFvGpPeCyydQ0u 
 l9m8a0yNPpdp4F91AK753nJflb9HsJ1cwvd3gpY6IbA+SFvXvc86O368jd/8UlHa4Am8u+0xvrdO1R 
 a5XjyC+gVngqYNqLUOx9ytgze3eaDROMl5JnDt8S4Oyv38Gndsve23Sric+CcFTBDKLvGgxpSoanM/ 
 6Btqch3yj1Tsn1s1eokeqcbWnlrXeCss73ecbCMM9uVovxAm4bs8PXG1Pn/nDRWr+PK0Iqr8Wk0r/N 
 JOaIkFCTOn6lT2vN8nqQAK6ZjvesGRniv3oLRW01MO0HpX13lHH4hX+6f7Ni7GZrJePx985N9rfJ4+ 
 slkBnkmf6aaH2J/fpp1Ed4Xl1R94W4vUzaUxXv9a5BeHstLfZyd0f9ah+LOtSH/k74hBGhh6wT/Wql 
 vnNHC1xSF/5u6CM27/JZYkuiZNnoJQfpXvDIYkm7lnn/QRnwHbYO0pHZipPNl6tmIJgRdqhV3PZW5W 
 j8c5YXuqVX7XsrSvySjJXs4f/bv1tXsvZ63I9P8WqHWiT81ypD5qEMTC365Kpdaqb3eYADZBW+6hYw 
 GEuWfDmaf7RYwV6JE1qAri00BOy/NuG5nQ3265EVZAr++z2vhKhYbTul93h2C6sklf2jfx2tUVQaqu 
 jPrEhdr96KqEM3WG/UtdpgnFMkfrUkk87aj4GLFPWlSAPpj3DELA2frjpWthFL/SFiYhu4PELymtu7 
 Y8UYHNwqQIQ5fH9vYjUq8ugmE/vo9OKmANik7eAWNntrIh4/wHpxpQmihbv/GVHhpcNrz9wpWf0HW6 
 j9ot14NeGd5NMbNfTY3Aaup3kUMQtaOL+6eh3r7c/+p5qpvS7icrm/LE8T4KcSG9WJWn5h3Sdj0Tnq 
 APtCHBoMR5uauq1iwDdc7WRNqa9yqmT53/2QsL+RBj8+f0l2zkAuHDnDfc9/3MAg8egqc3t1tfmqTK 
 345t0DXanbnqje3DUlNkEwng1cjsHF5cq6R4aravz4CXfIkac2+W3kL/9MDmtjDMFzYbAqr9arzvpB 
 jcbaGN4vNpYuNrWR3FjhG68Zq1qkmrVd9KqaIMSXpk4Cht/DnMLrB77RiyO60p/v6TWCtGa9n98Ka1 
 /m8bmu+36hzLqNk9fSGxdJuNwOB2F0w+zV1msLb6zoPUcrl1sgbb7g3atH5u/DV4H9zWnj/x6WwPAj 
 Wl198qKRzZ0hIsRbNpz6QyJA6eX2U+S5vN29xcQ3IBrLW++e5mmCkpYuc2Jp68ntZd8KxSMgXs0ed1 
 vyvPq9Y9XZ/HgcBC6ExB8/1lA8U0+Omracngnj7533QaL5aneBsw1tT3nrQ57DOuUonDyBumIwrgyX 
 j0yzGYvpXNLUau7r/8tlcBDNM1T89briRAiBFN/GFpscKm4+4dfXwNK9JWtyffJbGR6XACwZKfwrDL 
 rri7YNN63/jabZs0PkGYbb3MYJgYGdVl58bk13xCPz68hfVH/YawhcyvZuUG30Qu1jheg92JJCGwLo 
 xByZaG0VhOywON57dn8Ttj3RaI7fdmuJcdXJQ5a8ehvN3XFewssr6lhc1VcpLeVeU3ef63S7dyyLYU 
 br7iP+elU6rRI2H4fHgRI/9yygeWDzpOt8danVuI12t3kMXJsrm7F3Zr3ahnOQCva63UdnUdeT/57W 
 EQAODt/atFwTCqr/1bidZbWTF/b6zf/EKatwpoa80FV7hHvWy1SCO8O763JxKFIK6vYO31eRsyxjw8 
 79uc926aAizOPbR0iGx8ilkNJ3d3fpTc8rqdjOpkcFBNc1VZhGgRLUK4t8fzQ+2qjvSfsBxODV11ip 
 IAP7cWH2CqOrfqouhQ3p94wU90sYVqnLhayj43JAX1G5z5M0MgrZxAE0Hr1yfOjJZgOT9Tme8kXo/3 
 9Uz7KqE4ng2c9UsBNlrrIrAi2xoexEYJmkAqzdicGxoLoq2T2XTSTrtB6N4X3v95yrlfhVSG0LkPn5 
 jWNqdwhtFVsqOP7rI6cPPk+wXeNv4Wv57jRVFnJDXoyqjTrsQmFTWZx2CbbQe9YEUklWM+mzRkn5ow 
 7/PaDUl3vTj3AmSzy92OjNOgREMtHuUYrawbZhNooP8E2XG8kSFH7Aq0FIyKjNhaLZCizD3ck4c+hX 
 998NpzNouDJzVElJJR2Gm61fJPdeCiZfANF6H+b36t9P7dVlT4NFOys1xhsvVuU0OytjtSOe/yzVIb 
 PpBuYDEbi5lOXD3reOFPu9lkOFat24Jb7Bpqfr6L+2Tn9+dRb9BIQF43qpOd0tJu39zNw3NiarQhGs 
 MoxuplaJ3p0SjS73n4lTtbfTjE3Gwk7DaWtSAX3kz5++EqkiIBATNgyMloHZHoLDydu/+ellxvG7QT 
 VUEZX3Vg3uzfVhZOgU+oi0r/jqSk21DjmrwQ6W7fR1eaetzaflL/hgqDWuXr2GTJBmtEb/tWHlPo8I 
 pAIP75Iab3W7ocZekiYY/VCfiOwN3ykl8E6HXPIa+zG3RqWNp83Hx2H0yYmbppH4tWl60JUrwVciRk 
 7B968ELSzejn/tuGhy1YTPvDf1m37xB7RKaGp0SRA4xZak59zSMB7B3SrfYc2taTk7vQQqpNtb8Dap 
 wzCpoeqRSWvvfXER/YPf7PbEOj8+KBLsNXnoW2/lRSuE4Pau6qoh/2716qTyuG4uVZcfDLbbFe/+QU 
 fWro3GBpD/OZ48ubtHfZ6XTS7H9M/OENn3F1VxUn5XIWAdXFY6ivNw2EkD0KTc282VBrFTZYK/o3/G 
 sveaRDTQ2Gc00t58lr+vkdqOPa0dpwkZ+F9Dl0dA9T5P/82vzFF694aPAzEqgbpSx/XDM9Db3Aq8NT 
 h75evFeldqlv5bbwALi1omw+RcK5I4cy3qa/3fFToCb1ZVuN253BE1I43X8zP/bei2SAziD8YYa2F2 
 7h7D47PsDfb39vqNDDGna5B8mWRikNSkpPebnIZbuCewqJs5MX8p63OmLO3WBRKbSMPNEhd8ApNzio 
 14LEedCf7h+bqtCMQxsW7HpdE/6xxnxq4EaLriMyF5HXe+LXiutz3UWLY704i9AtW5uvwfl+874C8R 
 tvwiR22sW6FXtxGM/iRzXp0uq/wlXbCBQMZHV5FeHYJjGbmuKPLlU7kD5rSiEF2h8zkfJH9ugFLLGq 
 pi+XvLXDAbeHD0wJM308Z0HMP/f6dZ3BdCv7t0fpMxU6LSPv9TmfQ1gbP7kYlL/vJy0jJVd7+GxKLc 
 HvGQQSJJG8K3TFc/eU7aAoS/TmsKf6uA3Vc7XDrWlXk77Ppwg0ecXVaZocd3CyT3XBOS+9RwWDzhgF 
 ypbm29H0jmvOBoXBeSh7qc8w6odL83W9twYV97ZGGiE1qeAz9RPd8GSkKX6MI/8wARZdlhOFBfMtLd 
 cJ5s1m/IhZQoz8K0SzEp3XjM9yz6+Oev7KAefCwsf+KZyTUEgcVCsUjLu780OrFYv9IZcM12pXlwVk 
 og27sdHcuq3dfi8Z7oIkrlD7vQ3xdhNdlv+7Mh88ZCwbJwq5+DegFaN8srtd9Cjssdh1R3uNMh251i 
 e2kFrFK3TlUGdLDO6esnvT2TjRLC8TSbjm6aA3kSmnW32qCnUlKCCoFlY/J8/5ymXhNF9xUhyl+yb/ 
 99eBr80tS+jYHJbamGk7sjIVWQSPvxbMNLo7GH7p1KRtvcea0WqrqXmrQ1TfwqWy/kTGIru9qsf4l0 
 aU0Jk9lTsP5o3LnLvnrC3QhjauY4WOgLUEK+7p1ytI7j93Vt7UJPtXK6duHtEl1Me7WWrNqLydmfSD 
 3hEG+30AF2Qs++Pw5m470tfThx6hs30fsSZ299ebOI1cuTL9pt2sLMVu93QMS3PeO1wPWgtHNyNNj8 
 ur8hsUCtij5zV7oZb4W+1Q3XqZ+cCW/708Ttz0bmxudkJEqb6TCH7wBwy3/PDL+jqtWvm4yG+0RIxQ 
 TstmoJXzQWPOYQ7mEhpzVAQeQZetRQ8oGD0y7X5xMcPULKv+c6+2Wk4/KLVnfE2Lx7qxaj+Sni/WRK 
 2K4PU+RBuvSc4Qfr9y67cUdZhIjetdfVLRp5JEA0wrrbwo539u129Hpt7CRsz8i280bjdvrCl++PTU 
 tBs6yiqUI6yklaY46uYwtnPrDZ9INcjXvb3d7+py/MFud1PcQChl+x87FfE6q5mZrSvdVZ72sH4Kbj 
 brufvCJBrJKN4+sVYwueTu0lnm1nR+Py0XjKt5wp42XMFb5+dNh49y4tm/Ds4ABluP9LULi9zG2kG3 
 Le8HiVvith533fFo7c8qm+2nu46xcatXJdgn/JjEwHk5ukDvTYZboNfqV7OKeXwvY4992ngzwVSVmm 
 gU+wuEV8XCPi/b71tVxJJWcEhSa3draScFhYXwpUnZ9ZzvagIKA+zXzMtSBEXk4ju7XSqzGA2Z9aS3 
 OZXoA+77ep7uuRgMXmz0PAUOO6O2DqqqzMh6E3Jqc5mK32DBmWrKCr730iHWU0c5ujI4751rr2+c0m 
 d/XUTY5NV632m42x9heEml7L90Oz4cnvhseQDmqQefxaCaMao1We1Poz/1ErgFD/ILzZxQKSZSsLCx 
 MqEC913vlQW5n5DnzoyecMczDE/ZGf2CehK5xOWdsYdoD+Od1cTmuZGsgDdhOqihUFZqQTkWbVS3hv 
 tU4M4BOJkNd+zyfeH/r0VRb0aqpgb0/1J1vrHnD09LLrjFMIvvzCl7vpkMCfOsAq5/48Xzzx5adn1/ 
 vvgcLj2/ztWDS02G5X/Qv9Pq5+N4H9Wr6GK6hilCjn482lFjCwe8VPH3uke1pp85eVsI3rWWd5ptQA 
 emwIro//sFb91u4S/MM+LQSpfYHP00t0eHYYreHnmLWjs0qwSy2u/EB3iPZF7DwJayW16h1hh4fYup 
 25km0HwHS6tSI/xBH7QinuXW68TtISbKW7Qp3Dz3dp10GSuoTb3n0Qbd9afDqTo5gUW9eAUY9yKC22 
 J4wRtLN55F6u/XP9jRrkq1Rf+Iu69mfLZ2RFvFPMfnz4vcYAmSs2YKD3nvuurNfzLUMJePorLLqi11 
 gSeV3fEHbRxxuBvD2WkzVWY+a7Ul8bpLFyrzKs01vC71f+3tyClpBYT4Cp4L4XXpT6SzD1i5B1+GuN 
 hbHDINwN0FdNtFxYl3dwrjPby8RYHdjOuKBFimhJyqe1Q1z5vRKtpXe9MW7lTNfOocv6HFNPYDi74G 
 S/ZAK9duDzHfn1NNOsfZU94fGy3XJEXcIQjfYLl9pdLBb9nEMlQHvUe4U4no9VKxps6j2dA10QO/a6 
 qV/snRx0aUvtT3W6+Zl7hlX/iwBF7w9qjKA2lyzmmnKX3y2pDOXoHrwh4+Kw6y5T8JsDgSyEtjThM/ 
 LVKiQdJFx3Y6LvuA6qs2+7For3tUxUhvwEN+lpeMJu/A4icvzHmPg+gNP081Pd64zCy9Ic/X6dpaI+ 
 MRFGIJGGuZdJ/szpJfeZ96v7Q2dqi87KeKLmRsD+qteD/T2ATETk5vI7+Q6a7+W+BWT437hBzeQKN1 
 GY9e7NVcx2qsMaHlc1QztbSt33FlGMtTr32Cna1ydeNKcHtP9l0NrAx1xxv7zW66WSvo5oJhVN8G65 
 jzTaPW3Qb+ZSdjL+Pr2blMrZDvLd4XPG5d2El6t7alBjjXtpZ3qsLwSFn9q1GhBNeqTh6wkgoY/4KU 
 O0ngYdnGOexC9eSiotf2WL+ezJyB1+J33Vuvxt3eb/dNL0D+rdfY+5XYwtmEcpx2on1nlyNpbaVrZy 
 wqjleFgOzMk4lYcnOQlR85jzFtQ+8kh0z8K5heLz58SW65Ht49Q/RABDWJ4qmMddrmejlizi5yc2xj 
 /2L71DqT9gv6nCgxuay9njGL2a6qjk+6VTJXvUBA+TdDMeaRbB8ZpQ4f6ZwM4eBpbXeTMwq2m0PsIz 
 7/WAeqLf4uPAs137ZQBn7OgDRpC5vTdaoncrc1Oba/2CjqShCupjJ7uixltbKNyVDqr995Pez8+oTm 
 HHH+N6oIG/yYGwfHhY5+gpVTzjM1ofXyt7W0wn0i3gfXaKntF6T7bVkjMmNc7XVmtpr9bOh8DD+P6K 
 7BtQHttVS2jT0I1vPDOdi7172O8pPv0q0G6MLh84ESx6DY70elY00+U9e4eBsFj5xLDKjGHr5gIo89 
 o6AqbS9OsKnu+P1g+hCTdCuvvUcACYfapfY/xxzq5s+DcKUvzuwWAtJHdPFK05sP1wfoOG0f+sNOlZ 
 Z3uxI09twJrjCAgq66Y6c2fNuEjp6ShH1DeY5c9VxK1AfnW+KNRr42hbaNhUPGz2kdsIEDXzspBb63 
 KF15flwMABx/tzwb525d9ySb/Hjw0fvkkehS3daVRLDs0Rg3WudbqT/WV4LWK2e5Nk0rn6XRlFQezV 
 bRowcvSXLL0nR+8T65pxtMBzJk1V6dEX2VphH0e10jPgU+UkjnCZTaSSvgI0hoXDoGN8mt3e4Z+Po8 
 pvatNJsdjYLUWEWtCx3tGKKicLWPOE/fDz3hIOMv80Tvl9UdZ71R70/erM7mRCUYHde4n4we71tTPW 
 0DRpNNI6N6ii3/VKz4WKzH9PgD7piSyPZGueQd5/lhFooRVBrOYbFTO/bBbaUiPrtHYn3kNA2p3YeR 
 npsltEeJvlPVqhesI3SV8H66QjDG4VlbVCR8eEE+hbv/NsAs+hyu/r4/9n0h9pzKWKh8GfZtk0taE6 
 RCsW7ukTRbuZ+8UbxiA7km1d18Y9oWghydqyrErvk+0HvfO7JyHzNHw3p1QCDK3JCfSs4H8LP64u++ 
 dJ+7Tqrzl163gXk4tNTeF/epe6qaINCJsn18+0q+RHja/aoixNCOq20YAdGoQRe7QVsMz06u9nWZXe 
 qZMeTnNV6vel53N1YoZdSFkDtn6cMuR4Fv6nO8Id4bRbYKt1wzXvKvNsPI37mLkf3Di9GU8YKpQM4e 
 ddJv3RTN1hkFPrq9y7psVM2M8P4Xzbwm0a7gFjN+h8Lg0OZrsZoJ4WtfX+JknF9/dbyyNsGObqbu/Z 
 Pxya6Y03YwGZwRGLyqfPoHmgvnE86p7dFqKQ+GjARjq44LbN3p6Rlx6CvH3TXnf3mbouI4s/2wNO2/ 
 i2nv9qMHw0cFGO1RWI62d/Z100faMn50mt9qyeS0R2tpgzC++NObwqxizZv2Ro17k7Oys/0yCdc9ZI 
 YPDKk9abgQzG7pmUzuuaGA9kMEsq1fV2vYVm5MieHmQuqxZteWyI4bQ8P+RdWY7q0JNAn0WAhiRmCg 
 4BhlkFlEBAYcLVHDAAWQQRFGfvb/T3Un/Sd95Q2KK2lVrxbI2b/K8t27H09XJbtnxM9hVz2tRuq2fp 
 +rV6MTACkarj1MxWNd/oduSfQCPe0hjxhHyfS4ToRhpRi6B24XZILoiWFeAySLSB/3jaBW2uxp6uKc 
 NWavYDoKPPLB/OFWN8QosJGwh3A+vOvw4sd2x0h08p/h81xpdJ4/FmcJSJfMcD1EtQkYe0MiF52Q/S 
 369UdRM4AaEtoVDvyVEu+ZmxKYWoR5E4xvKL3IuelOOUW+bSdSJ/7phdy9EzIYOz7u4MRQuKvzB23T 
 tQbx1Uo/yxXVXXssKV8eirbsWOxt3Ymo8lmrNX5srfiC9KLoAJy2GTSVjgDEfUvAzgPoVqZF14HMyj 
 Hd3YR6cGsp8O20d48uPoca4s9zkVFgC/Tm/zTSFt7b9PgVbM/huJtgdPg27QYuzCC08NP6tl7HyZgu 
 BlrtxteHY23duFWJPf2vRKxZKdMgMPrtOMdFgIrJIrxkUgO3UubdByxGYSJT5Y0GTNirms2lHqhpMo 
 dND06oDGTWPnNxjbHFHHG/YqJqLUqXaLwt12orwZh8cULvp9MYXa7j5po9YX/qNlB2Dxv38c7VfTQD 
 ooTOmV6vNTNV3mqVVTUxt0ogX3S+BTmBw3utP/Ym2u3xfVGRUXXQ6f6OD5dvOxGXPdt+faj2zkBt/m 
 aaVCYIspsgNnUy29Gs3Db0HhcX5bjUQjqn4PGzRaeeUlJKaGUPGOj0TYzttEN/vq5zWDgdW2kO3+u5 
 WcLtNuRqUh5y01B9dFGQwMichBV6TXYNrx+6NHgK3UW5WLRD6A7E61CnHxp/L4ldW+KoKS/HP8aRYI 
 3fs1SefjfhKJZ8mZ16c6Ssqik9XR3P1wDElr1c/xubtnQrU+Z+NRdlGyK9QRoT/fZ8cWwXc/x1ZAh2 
 /znaNRc1lUICce5rESK9bL35WVa997bam78p0Ic0vRy8YGIJ7Hd5oOvlNmgqmhyZfhNc398kH2Zy6/ 
 c9VcsSKMNd2vGYv0zhI2KsHSA3HFeCeKHb901IAvl7clb8TThdbBQ6ta/CaOxNw1i/PEuQIUGjWbyP 
 0cLTAi9DtaE/ocaSNc7p3K9rijbxHP3ro155TVJUd/3BeXWhQxW3h8k7bBvz3vEMTznr7vggvT7PwN 
 TKghrPS5/+qbROH3cpTvP5mzyY3T91cWfhyc7kofsaRg55aZ/oG8V5tlBfS+KUvjcT8tT7h7tLv7dy 
 vaDBgOThJDAR/1S5aM7Uv5lzEbNpY8AQ6O60O3OSzUOexVtD9Y5of8jUxVj1Q+hCftW2hv+I4BvP4l 
 Cu9jXq920Inhxfi+G3dXouooFHvS+l40K8K+Pe4MLz93PD46YPhktT/+ceyag4OfnbsUH0KmXD+96+ 
 TF9eeniN59ej1+ueY0fHTRTng6yGImx/RDvfI6Qi24R93TirqUjPsMbhcnjfDqwES1ffCG0PdxZeaG 
 fb6r2Qt5Ndua20enpYgLgYxp+sWtQuPuhbVa92p7Wln+0O+6R8gmnxDbnUdyz6m+uG+0vQKiY1fCPo 
 V7zd4Xhz/jZZ6Bvu5ZZ67snm/+dllyPTtBd4CNyfnbrbVt8eqzjWbn/UIGr6JMxZVDmNw3Rou3ncdc 
 q4zkhfLbbsizBbhMDDUdvt5fbbXuaNqf+IAEG7kLTGgYx6GV5KCd3C1SbyuvHcvgo5bPJL3VPzSfAP 
 ViUcFQSOxvgVdlohFYDgcOjm+/MvMfyNLEKa8Kew/R5YCNfyPkSWJLtn/P7KUHTPcyKr/O7IkNnrdS 
 3wAtCXlKZ5Gy+PRRLV2al8aDf7owAaNzO5M/k7yyZzGbtmgb6s/9kKz/gw/RnWQjB/4ZKr+9uttTzr 
 ujEDetrju8NAaPBYpS74MtN81N799EjY/0w7QWq02bPeSP9OocRNxa3bm4UGdWF4TctLQPaw6HZ5m7 
 8YYNVbPxbF1AzBBitsl20Qn0MBsgd6G35V/x4Sy5rEVFpS19OFcHX8Pw5cG14FlzwktcpUFbL/JMLp 
 Z6q3LbHsTzvhK2QyGkY+gTwbdb9tVFPPPFDxQK96TmnlNginu7xNblM51W7vMAswYP/uDZys3ekzSA 
 ymrdpX+b2QpwXabd3MCD28hcAfW50nOnqFaRNUWBr/teQ35q10KUv2zz9frbnegx0dfCQq2an9G7tX 
 uS38MauafRimsvMXJeEAb1qn+Ssd37jkiuPPT9aM/t++XI7Or/aTYfAOGvY1+r/PpXb8jzNz4ukFzl 
 No5lbzL+P5t0MP2t5NAO8KDO/RmrvTfTbr0nshQSsc0YSfW6dwYSLAOtGbLFbA/Zljn2ar/0VLvvO8 
 UDSWDEvhwp47Xx70JhjIWeU7DhOotvWP/38aiwF09tV2p3Pa05hd3L2Lq5ijf+5lJSMN1HUMcX/n+C 
 U+0X8WbDBc3uDKxuFLDmmTYr08VVEHkd8tvTVeNHneTK/ShfUwqzvx3vbThlNAnBABrvWndCQ83fj/ 
 bEYM1UVT20jQN0MbdgJd60LTn5/+4Su67R5SLQhpWO3uB67uXjtPanQek/75KrnrdOU91XjT9fxuLF 
 KvS34E+G9Iod7cz5MJWM0Q+x1br31VydDlCLP41v5ox4P1IaY0PAa/f1ID5llhn3KPDVRy8rRuDFtE 
 J3md8A1u7OYm9ncFzbT/vVvakUohD4Rl9h5vn9Ye2OlGnagqTxsHjbW/T1xdvBh9d8fAKfp3F4LLb7 
 4e/zYIJmHqtPYMRuaeQ3uwBBk5XGB32ygwcDpbXJ6egjZkh88Ntbj5Z94Q9Wjh/djkA1PR8rcxrdeg 
 siyFGD/fXnbo8Q1ul7+zS0MatW/fHjq8PLw5wVR9UQ+4RIykoDSeDRf7zuv0RDA8ft+MMdqxHL+QWP 
 31F0Pvl+YgmQH3JQTfO8k75adl97S4TuHKyygU5k4qra+enSuJOlvuD+ZnclgPXmruNwr+eRuudg16 
 W2QKA3j4iQd050Th5aKN62M3MJ84F277UremzN7KBehRx3TXX8vOv/ZfWFKIG50NFPb87152AQ6cYS 
 2a72oHNXviwt2Yd/rBVkEEt4hRK6Zfz2qR7v29m78/mfd5NfWR0PWPxAWS+qz3A20zJ7X5qW3ZKRbM 
 v6G7+x9KFgyR1NIB38tOwTw7dgYjeFuN2CWlDxaOOZiEV1BrTFIwjgJF9sqCjIdxvDYCuFDkbDWiES 
 qX8MVp5GZmQiE6NCK+f66WpUkTVqw2uuEqQ/1bsTN9t6I9mkOIwaFSEfK0p7Dx3orZH8iH32y7cQGr 
 Tl/Gv8zJf8+nmXNWWEH1ojOxmzwMw1l1h4r8Bhh4oA2B2agi/lXGqzvjpwfF6skw8/+0+ZSJ/lHB8M 
 7g9lRiGX5XX0qstqYeu7OjLyY6C/fTU+jDHbnMRDUZ+w/sOQxxoTYCOnw61MbFdtySLFBn1ilxtmiP 
 PyOB4yYxJbqEVSTM7ab2MmffQd87bvdn9K7ycYglDdBbJIufauqC15Flj1LDbdnP20WbDGg2V7/3FO 
 vj98aHnuGbbRF8j6/ZIgeXydleZAOrUj/GUnAefXf5RUr23f/WY++ciXWpxvSvrW5dV5qUKYE9A+kL 
 Utb96mVtEGuSMf5Z0ZpMdezSarOO3t322T49x6+wsQ9NL1fmd6bc/S+PaFO3MMVURKDtiepNqOXasB 
 KvT4SjbSjEHzkZA9vSWuO++zZBtjIZSlFBtddy4robpMdx/ZiLS7Sovj357ZP96GytS9Vo8fXvu9OJ 
 Kyy1fKG2krwe47FCx1c+4+qR+U1fldrxazfe8orfPu93xxlaZhkv02IMcm+UTmCK/FqKmUmd2Oa+0l 
 rpJiqIhtlvPSLyYyLLH9BJ/ljlo4T43/b+Mcv9AOpOuQeXgJoFlvhGsPhgFHuRWTubxDcKRXngxI8j 
 aw9KLT6x6oocHHTyf31zvM4Euk8d6Oxk0udFVa+ekn3QfbSbivdX0qe/R4I03Fs2A2CNNZ6QVbbHT/ 
 P01isF7aPw2nAKegJbO2RiuzQzHfVzDnhANUYUPybt7VswavAEnIOKvdzOyqUrRqd3AY8Ync3W6L3D 
 +r9T2L9sKdMoqDZtl1g+2M5G1fY/ljIpWG44dIj+AVFV+d5u7ofcHP3Z3x7bJdDv8LKLL1G8CBUc3Y 
 /qUvn0Ku11PLtgARvzFqfJPrOYR3QqEHvD6E2CM2yEa17w3mWPskSA2lV9B/pavRXhJa/4DCT8xyO2 
 q4+X3OpoqNISOT0sCfoy6qQXWp2t5nD2a7XBRbdmcyYcuuA5HU7OwsJvRe3WodPEqjnsVGR/e9ttkC 
 V08+VH3dDnsX5bYE0ZAbc46xnoyBw8qG276atc4yn7Ta9qN42nPe0H8nZ0zisuF9rVe6XZZeEKjfPd 
 OTPF4prw9m13uz63aMxPLqPond+jabDLIjO+gKCbb+aUY3GvSebt4/1AquStYSh6XCL+3kPa6p2+ez 
 jw8yA/kWrdFfDlvnaBnWk8GbX8+Zg4EzWprsHY/nDRQjHErq32ua4tqFtEYeDUzifYjW3a2oaU7woX 
 wYkek4lZoE0XbowD+uq7YDz6dOpZrZk4gHZoX7oH2/5BnrVfGgfeUIBKazqB3mijzVhaOHTuND7d4X 
 XJ7wloRvQbVpaXTdu5NbwKXQow6w00SgmdCoi7aRLT26F0nnhJjJU6nt/xxOOiYKrfpQyj4z/r2YcW 
 J572D3uYsmSWIPBSVWpjyX9cClBEi+dl9tl2B2nl5MFa/vo+c1k1jTFpWpJfo7sb223UJ+ti990nod 
 ODOpIkcjg+ws7U7H77NxZOvSdVOr2ReX8714FRn6t64vPCTm521WtT12N9uN7vbza4tSYIdzVsi7+Y 
 tPSo4GKkGa3T+tgggnpGvr589v4354+fKkvBubLZmOtnDSllDOJWJulPs0K7QPCJZFWG/CLDx82VEL 
 1HvwjtbjMwk1tXWL7kf6sCtdQnodsKtrRs2GM2y/bghMOu/borbbZjvBapDVWJxSjO+h/f8pHlROGT 
 ABoPaUHvrqGGdyBwIQDvQe/e4f3aoxhCDD/t5Q/xQtNo7lNchMkUwLqWXCepVMKy2sh5L4VKxLo+YX 
 0fisbTe4xl66wML/T1IeCMHI2sbAm+Zf0lXaxIQvQ2i4pO530ogZ9PY1s7xPv8ZNKkdSZuoWZjOzf3 
 99Ac0BtvZVbjNJwDc5Rv9F9NQXin2ts6rvz7UNIBWKwM7xgB75ZEI+OXl2lr7ZYLf29nfB/b4aFfQK 
 cpjhSCu8HXVLXfDRvt3WIUUYtISqEoPwLw/Jkpw/5S3GXF/S3C3Fk2OpmstU/FAQxOT8SZ/5q6r4yW 
 4+5G/DS+owQ7/60HVlnj7ba9M/4wIVQ8f/9sWxUcn+Q+uXp8qKxYvkTUqnAoJQyy3rNIQk0QfpbS0G 
 PL9+Ds0M41vbF2lgrrg0FmOt6N3iBDqHCygZPCbKdIdHzZiufI9XoYqxPJTS8qqQTZT+0lF6p3VwC6 
 WoYAP5n4Unuo1dKYObqu67w+9WR0ZY+6w35mrm+Ldo3ZLOEaXgwZaswa1+1ZQHrfwO+BVYHSrkHS5v 
 t9+PnPz/0jfWqmdsrcls+ZBiieyQAOyc8CWiMzwsBAYul52BX/QstdTxnMQDmpumGPlEX45QGFuraj 
 CQwhMaNn5ajOP5YqYbKTKrQ0b1IYCJ33OI/grWckaplA5ZRfoMNEAszboz1CgIe522P32/V3QzhHo+ 
 h8MQKuRw+AMZ3VSO0n8Yh/QldR58VhOftxXKzl9TPdV/yzpMSKNIsZ+E85mKS3ZIO/oj1EsE5FDywd 
 0vqzPBHDZb8fIetpF3JVIBnvrutMP0/t4yquNv8C2Nkha+/yKevX63gML+treXbIjv3vSVmzOoFaNU 
 3P56Fa35HU3YLuzOdkhe40piTrRq/U5jo8FHU9iKKj5zQUhL7Uj0CLak6E3QYZ2m2n44xWaYO63V19 
 LlpQMsk44uG2a/ECl+bp4u9/nWq/Y0Wp73DjaJbAT0BpZeGbcRJ40tL8OsG7vCwXLP1sMfeTrU1EHn 
 3QHK7RDnHY9z49Szu0+vcHBF6cL5VFW0OPM9WD9Iwqh0c377QrHE2ZtOfagKlFVruJfEjxsvFaZQyF 
 JD4x9lTDOxFdNd/XYstD5Z/DvxsAVtV26HJoam1WTeTx2wn7dMmiLgTFa0LIewL6uwC6J5dzruiUQt 
 zeH1+wkPvfla/a7BtPqodvLv+a9gTXrA9FqfYKEl15LcBgeTGPNPCnnwC++t6j8FiVgFBL87E3uABF 
 Qnd7Ifxw7G6gTV/4s5tDH+FHlzA8KSxoWaj/XoYBbcd7+O47UaERmKXirP2EF2VkY2nmenxJPklSrq 
 c265mebTC7BlSPzOCKTt7ieh3Ofa55lc1R6PQBWqtitx2kHOyu6w7S1HgneC3pI272c0mV6YJtBsrg 
 uIjuV6IskEDAtvlKtENMUwVvVfVIBT63y2BgMH0i5jd6uMu4MYPR0qR6308GkUbmfhLB4CMd/Mx3jU 
 mHuLZq/1hTJGhuDXRlJsiNxuebUL9KLailbaQn1p+F12QNa++F20d23DqD4IW9fmg6i90OIiXH3L83 
 Dw56tiU24zW+55ilaZPMe5WXZFzF9YuZp6uG5P31HtlhK7tz2N/JKox/a8xJ9h986DMlwOAgoun/ry 
 Tt0V9ssajp7mVnqo3pfPchrCpHApzeB5rqgcy/AZ1NDteiyPmAW49/cRP4a3WujPE7Nmrblw13iIfP 
 rRIYbvaBsYvBiD0SZ+kRlbXH77Bk0a/eSWSl1L4uJ36WFQDuHC2j9GtRelLF2KGA745gveHF/ObcLZ 
 7yZfNZQBW1l15kVsUShNtqDMwvqL+7pKUunFl/Dh6bc1flQCmoyUa1SvO8L9JDhjRa6nwyk9f7v5P9 
 bRCQrz1Obsr0+O4me2mH/dVT61PNqH+tzGKWbBlIkeIf0h9lycfwM02GVhdGhcIWsHrLfIad+Kt29c 
 3vJFJ5xvPTJUee3Xuz/nGxtXNOrkfnHnuNg44bdF7UqPE0D/FSTEnK5RPudTdM4lw/wcmdiTBGcIhe 
 bp6AQLteg1fbzs3cRFUrrJKNmO3Y4PKvJ8O6QSgMgWbgFQO1qtlvNnkw2EQYk/rUSsBdTnG2i3y4Ez 
 po5O7zkt8sN7Vau88cS0sjxIT1C+LCzhv0hAb1GHQvvg5qISmG1LVr2c6PC/O2FP2epySu7vtfqInb 
 FQjDGW1+NdvLsXy1JLhfU9fx8PsRtu8LMnQt8quXLIVcrvLsIsqkY1BZZb9XCh7G08oGbt568Vrt6Z 
 9LhroQ5x3bjv2wfXm718MEeLkdBtGj4Y0JgA6uipR0NJ479x8oafLL7+pNDAdFRSk21trIxN4wntnL 
 rAphpRpkm/AcxrMXwynNsnoLBhMCl+n1nNp2isz1N5Mawk+9jr31S+2P8ZbwG6uLzhVt7UMN6Phw4l 
 jHQ/tL62I2Sq/nJQ2rWHT0iAA2b8WPznJHr+UgLpuRf8qtG4MYH99kEOakuYgbRhUydA7sJcJsOf2Z 
 0wauaHgxrfAZYfJ8+zpAPHqrcrh923TGB1tL9ZdpbebLzulcneB3FFtXZJdHbQu2LCupXWIyHb3pRC 
 +sVXedqKN4qVy71eoE41+xsZ0wJT8u9klqhob85bKogcPqpVCpU/THTVPI1nm1C/DDOueAjXqbEdBo 
 bcKM6LtN5d1o1D2/3uxq8W3azBbuKn9Q2cNr91reaZjSQ44AM0WXgDcW6tRPG2eo2LyaJ0USVWv+sD 
 yREBLqO3CCUAdHo9l3peInEGV5fbXXLNXorn80TrVWeLDxpWO97c1c85EbXORzHAxvOv+vSDhrWbAz 
 +mGuF6yxoFRxkNk0M3jxB3ORJ5fgXxMsG3XlA89LMhszPWTTgSkEw+jkRu86jLVJgbhmfHQm2hG2B8 
 T28JveI74HzgOt+uaGMFzYLZuZ2sJfyJaoRw7G1tZ/pxWiupgNRdeac04/DUu3Di4iuLDqV6Fs8731 
 0pIt9smwVOIAEOtit7MkteW/vvYXhj72x8gIir9qzqAC5ZjtQ1LaJwA/tqbqTiYdGTdmNQIQt6c833 
 vtIIZ3Nbmud7fLPeRUyf3RvtnMtDH5xrFZq8iKE5TLLLaHfHjfzU+kZVPvf3lS+XttO47v42Xz+kAY 
 Nz5gf9dDhUNPDqyC9xs+yNkbbP32z/mO2UdVwKrMob+zq08OvCfU3ddjJjtJJEYMJUwLyNRsv+8UEj 
 5tTA1d3j0Djqy/017ndC/Ye1Yq3hqjiFr6sM9XXkFmJjc+n3TAOvb4H6tRxmFzvtOZ8ub7QIZxscE/ 
 XSLxtLDd+XV81WA7Zo8PPuHeujZf4/R3ftOkyJ+qzR88Oz8nCOI/7i4NsQVrbr5xw+P0+5Z+61TrW/ 
 faF+V066B1pC/bmONeSRssYtJISqVZCCJt9C/Im7Kmze3h4YsBeInWT/a6oT2dv4yODPDzweLFTDZW 
 cr4yUTVZH6PJ1630dagLvnW7kfGjr3RkC2HUnbMo/9e0HtCGMk637DF/5D/vgvomUodOZgE2qI009H 
 +S60vjQAbBb0mrZ7T80xO/lsLlarXgT36K55jU/2vi2JYNRIoO9cpsw23JbydYWxBvr26JxGsFrQsH 
 p17Gqbss3m7Lng9HZ0DbHer6fsnb6UfjEV8ImtOnnhLcS4NNKwAWSrgGL/PHYFse2Hlwq+WOcMk9UF 
 /GYmgw0gzxALSjOV1N1iEsfAP+gXSqbr8xa63oRdaT/efhf6Kdv56FzdtdfnHu2lpbR2zrzLjFPj8l 
 BI3aPS7pWhqdjjQ4j84VUtRfqHUPp++meU2Y4HN43ShNEsraVxW19xk3snWscZmxfohfD56ChfjGvR 
 9IoOaCvUNUw/zK0PE75UC+SwIEiSbp3KXkaPNnqGV45fF3X4nmcsCf2VcEytjD3DxacfLSP1NFNMu+ 
 77fIAG2/sOdm399e1S+75FKxWs5QUbYx5+xl7mrTLDJNkcvraLKvkAHrOlsfmFCUEwU3xCWceelLxA 
 IIeFnj5tntn6hVLoL8HgSk/tX1G90S/APWEfSIHTWvm803VYwSTncMlgzt8+uit13f7lx7mu0F9sYu 
 GzeUaZnDVYBCBmZCdidNkakoy8UaCUD1hQj/JmHcAomklCyZlz8vnNaKDaQs1z/GwvRpS+iZKHnHQ9 
 EDML4jjvPbXK6akrIKBXvHlrF7jkezporpuypmG5ym9W+2gaYfzUCNiQ+fK+yX3c5vD/eqIPXfPeuB 
 QRBQMje7en4MGMP49lOExRyVgLs9+63TrZFEoC+3Jiup/Lmesr4TrzJnJFdl2D7z1qnJOuP4dRnV1t 
 aL9YRX70rw2On0+A28uKRSXSPx11s7qDS/a7D5Fdm7s2BhCPbI1oFhsOyz9LmwepD03nQO4LQLrUhH 
 boRNgFRW5F+Bp171jlOW0/h5j76HSznofed49I5CbdGlV6mEJ84KoLnnvIoJiI+739d595oGnmb3Mr 
 8scIWM6SeG1eXN4OV0WU+bhPtU0Em91NsH7TPld9bL1cj410/s0ZEiXZJx8sOSx6m3ZK9mdUl+uHOB 
 YLTpFdgRmK3f5Um7pVIbmx6otFuaYqZnWljtdrOItSEKGT5rfP+cjhqtp3BGMEdAEya0gTKdHH0q/6 
 5zvXLAUGubMkrxVWOCT6dawpWDq57S5njNzx+OkTUGPKgLw7giVp1GWLxhtMJk93M7ygV9SgpBaQGZ 
 2YJPgq8kdH0t/3xXvjEvM/nh6lJ9dQak/L5t2ej6bUcAraT8saLLSMfPgfBOc6w+EsTMgTDCuI+EiD 
 YPrxup3ikqvukqMC1Vh4ddw7l5W4nd4+5j3idl9V18U1Ny1V8VNXOHReEtL0ysW376PO1atyFThTuf 
 Wuz1ot6u3w/CLK+3Vmx2IInGpvLBCnF/8GzrCO/fH27X2nWIeNPPwDfe5cwroD/ZyjN2RRWLyoie2m 
 envdW4r8k/rwipvTFp0n/UnteRx68305+0m3ZdWBByqLXnu9esaBNxHb8dejp2uCmwxXEQt8MP2Wv5 
 ERT47lUpuYO3EmPqLVe+rX/sG78ZKBD7loY1Fnj5RZ6+d2Oxoq+81b6weQjV8SiK6+IMAatcf64cDw 
 zdQ0IknRlYmBOM8jrGSPSAP2z6kVW53n/UNynn8hx0YAEuBNvSnt6h/cw9ntpCG2vndZeKmV8e3btr 
 5wBpa/Y6QkQle6Gda5U+d2UaYBmp3LxM2nlQQ51pbdM6pDm4rHe95Ks3lj+KYhThX5x0dRiFcs6lv7 
 lKZelAae3J0BD7j5xX2nUr0orqN2v2P4uqLc3L6nQ+1bOm5d6eX+ik683vD/fL1OfvFZb0Bw6vbkHp 
 29bEMlGnR112jTQmZMSaL6jKriP1AnPzRym8EA5l74GaScxFXAlQtBpEEUY5FsVMd3QJiIM3pjfBcM 
 fq1xeneQxkL89Pim8ojZf593z6ZV0Hg47ZfgY89pFXtese79mXB89zNcCJqG3Ij6HPOfe9Y3GKs2D2 
 JaFHnUAmVbiX4S6c6RutCOpbwD94IEU27FE3Xpaj5bdgjg6H9bA2a60l9m5uG26pPd/mo7XxsshIn0 
 LJ8zK87cbMah6E3XfV9x/U63vjedreDSW96vjtwpfcO/dqJdytlFQour302oWaT5LPtKWgfrU/V1/x 
 RB8bDUIyPrh1Ir8a3e+mAo3yatqOWEZ4G4y2eUr4/D2+VKhYy1C7Y9m/suE4VXs1Yb4BRa4FCfE0Xs 
 tpl/inAfHqTF01C76v0Eo68LRjd+mahO4bDyK3RyYvDjl8Y9eUgqyWosPg+X/6m9ob+KCKXO8plSKK 
 34bSgJ9DosVtvn0sWkJPc+RnHzbCDiXJc8QZm/zH2Ft2Ab0x+y2XndUJpRq39VveZdYsefZ/rDrfK/ 
 FQBg1Idr8AshYC5aWwf7W7mNb9m1sU4Z4GxN695rhwpuX1UHrSZG4DHWDjWqt+T3R/sbWcThvNsNjs 
 EHWjeAIeJznbrRG0qb4kU/F3MTTIQjkdUuafAy1Ho7C+IEl6ft96Cvo8PH5a4jy7Ub27rtWzcAIXl2 
 kn7vvxmqoUD1lUkup0HxAbYcLXEKJo1A6qIFly9/un4ORP7rVBr3Y16+frdo4si4F/hfNo+1GsS2Uj 
 8+eZwQ1vN6yx3Noen7sqNHqTjrMiT0J43UVCwzRc1uA0/MGniN3NTZBTYitYBU8rDy/2wmalvaRcOH 
 tlfp5c+q/svmltUBJbHHFsCbHuKarkZ9YMOPupG7+OTWM9qzoOZzltlK2he8one/V7MeFedb+T0qdk 
 jW/bhRt4IrpeCGYuv2WMzaNt8fHz05ktmifN+HaxbdCgql8MFwCp+b5rVTFHuE+FhtTkQgS1h6QSuY 
 JWl0wZ4+ZhpRP9lHTvjxornER5Zm1MhWDRMPZKIzrx81uIzDZvUkFqV1XzIzp/qIvueSPHtdhHkFO6 
 mFcwePqOKnpiLXLfW4ztgH3vrTaXnbDu3DULf+1y/47y5GW/AG+EUbaKHsZKkeldctjqNxnieT6Mqn 
 hV7m+/Nqj9r6bsYoH0qLaexmvSq7luiW6kmnKzMpLVzfdLeHJbulm91zqMVUmTFiiTWK4QD2mxTquf 
 jLwtF2ImFBuB7jD6VuvEcUZmOrW9xt45unxXxEr5p9qgHk3eKWPa+fumcWqvYr15je2uFvVldscfWX 
 m+3d/PqvvWTj+tVgry2y65cE00wrwsT356crpTjf1NAAbqDTrE2Ig+q8oTSr6aKt4eQC127+HAkG3n 
 EiQu7xKk5l9vlBdRGATW5q8x96JW7+nIy362ZeScxg+pwDctUspjjy/5dqna07uw4O/LTcL4/3T56h 
 QQ7YGPwHK/B3xCUnBzUsb0Nsh+wKrw4vnkEivOqQzNE0QD2eV7CJ3e5E9m6gLwayuMA5+wuc70KpJc 
 /J0zBx6lhFtnqOYC9T0tm6g0/anfdt6aD886LKy8ZeDzJtSN68zcG1KA5IJQSDt/ji8fY7KhgLyHHe 
 2Cz6613f1w7erpNv3WG0MenFaDJrzrawd/oZnRcAuBcmu1INzqwt3B1ww7GjEBNfdN2B2xImh7dvbE 
 xTcFhdYNs5j+/12b+ZFS9MTaztn2ynVzxK4eynbs6nWSUr31y8/XcJvaTQQwvbY6oRzr4Xo4IN9vgZ 
 URMp6twHXt86TQV9aX34mktG6FndKMuUPtJXij4Vyh9RKtJ6UctgPreae6W3bJSP5k79BmT5eprWk3 
 ZQC/j9JwaH6N73FeQUX3f/CQD1iHPGMluGPkzFJlfnja3FxPdxuCk4/zZU3UtklUu66E+d13e3tKoU 
 b027aji15nx+8BUOKHb2r+yNDhUG5F624IX9LTUn9mvxK6PuteLYs5cPr5InzEUVmUaHwsa6b+73dm 
 TVbCxOgYP93RKMOlczP90UOguoPtAnn6WlxhqrNXlaNRKlcO31hvV/PmlvniuFjItessMPl112Q6xN 
 N+7+uaxvwT77WHV7q/pAL858YLS8bbZ6twe8mhTnazzMdb7tltuR7AnlwlZqZCe7Qw+mkW4vXdn+Ux 
 5Pk40KJo11hXaWMdKDlgv/I0+KDj4i4Ykp4/bVe/tpdGr80df0zrTFFaz9ibjFm4iiiY7OrnMhuzkz 
 JP4Equ8vVSCKJJH5mVM/14UQoMaCdja5DMoj/OD0ThkN83cLeV4ddmDi07rda02f7WwIq/P581ge0P 
 QTJQA05g8CkrR6iwibrreafPlrO3QYDTi0J15b/AMAkZ/JMEwvoPZnYZdtuqPWa1sT4GfpbUmpWL2Z 
 /78IJYvH0GDz5uJfoSB6mLy796UESZNFg+x4c6iy7z1ggECfDal8r0Pjxojs53wz7kv730NbgsxPqu 
 uSIBfkpuGeGi0O9YJGqDNyQZwm5KFoMf6i1w4fJgur37Ei16vOqnPg2llUej3ERH2Vn6CLKLBoqo5+ 
 JRi4v6aCIDPOSOIcMAm5mftTqrrERwdaQddeI/1duUtAJPRVseHU6Zk+l5T7l+k5vr6SoCv68bvm+f 
 OD9xVUm6lj57y60fU9LzZBz/WfPpql6z9EtwhSG3UPJAO9ztqFomN7oiqziIfojRN8VNbCMLaqTGIP 
 krYmmabBDsx4vdg7bPS6yeqZnf+JCtK884gs6kLBNN17WhWL+PFKrlodMCPy5FG+eNTsEV80h5pA8p 
 IP8mCNYgGYvu72CAw2Cg8YnDM34PFuB7vQbFh5loTHMKPYmUedhdmtugFk3Qbyva5/tyeHvv4tmgND 
 9NncqWJl6pmzi2yU7l3LlXXo1aklQpL5t1YCqBZA8L5Utu/U7zuB4KJTM5CeWV6daR/HSDybjOtdyd 
 oA60O0XpB9Kpn5hsnQPTLq6sUgBcu/Sl3F2dAQnDn+oLxbsq5719rS67ANvsrHshJ0F/Ry7ol1uB7m 
 mf1HJBND+c4z+sa3fJWX542aTXCy1plI827p89cBZqLawmaDi5Wdv64Ow/UYQLv0fW+lH3dNDarH1O 
 IIkW7HnxvSyagj1es0hjkjhN3VkpLoPpH40atHx4/7fQ9qlpUuz8YfF77aKYfj/FlG3mTeNu4ZLsgy 
 K1KznYBeZ+u2kGzb4CFuF+h/Pb1wZ/pWJvZeEs5LAIftk+7SwWq0b+/8ns3hAb2XghSTdleSgzMBr0 
 tyWkVY+PC2DaeVSDyd9WGRWNpskE0bIPjwcf9yri6+0rAEO4e2P1xaeOnWSeMWUbel82oXvluoctpm 
 WYmFnPwk50p69O2iux6JvVsHiMHoSZ9XwIe2AyegY9Lmi45kh+knnUgFwfn9L73mPU9d8vF5AWLw/t 
 kK9QHk+5D4HW8uzYsLO5RW/5ICdJiI9Gf9E48a4TdrQXBl3m8kPa/vxfuMbFfhImeJvn3EumL/D1dP 
 Kd9ZpJpPpVPg0d9/ZlO52u6RZJaCax+rpF3G+cFRWDb/hyq/ZUKTpW3e9k7Tmw0m+5kxxi83iiOkF8 
 Z0NIkEdoGtfltbkabvEobmpber239eD034H0LKaAMFi2H/XqN4718mb/6X78td413jey+j9ttp4jJC 
 s2adlHrVbwlLq/n63n6GsNFaVvTSX3npq/3bZv98UpoDYeet9u+1jWks/qZvRGqD2IbqbqmhiqJoUR 
 WqTbS5qwSSWGl0wQO4Kr4qbvuynsFK4R84J+5haVcN+h2jnrYiYZVan9kGrnqn/e/Vr92Vn8EvCBgU 
 9c/Fl6Q/bLawDdjDtSmZ8g/92vf2QIe3LpAG+O2c7/2a71fDsaPNKa3xF44vtndUPpjjoEHJ0YRKIi 
 V/Wi/eNNDo/WHPrVAMDCh3VS53mAXO7sMVU8bpC6AFdC6nd+1hnowR8tdLO+P5wX8btxCqFm+Q/p69 
 iXcH9cPa/y7RVH0jnDIfNGHmMFtEEW0Na7iEjo8/TrC7RTJN6EsKjhrC++Mm9THSID93pRMLsTzUuF 
 porXGiR1AvcEJ7RKj1N46B+dQR5Jq2zyvzUptJXV4rc12PqRCGDLot7JLXwgnF1+oXjfQ8a9qNSZRE 
 ar1kaRuboeR031hTxuWO7Qp5nqUJjtT8uSeXIj4Y1zsLD6kYza7ncYDHL0/wMHsejJ+3bFVBYBOb/u 
 AD9Pd5bkcNaUDXrEvCM1uVhHSaPIyPwMngAbeHKA9PECNRweDdEq4M45RfR239q7uV4qX2di/eTNPF 
 s/EFyDHmzfm5vGYNPQ2W7lTq05dvE7AvTocYLqCc13mbAqV7fA+LfQhq/rpQWrysPJya/KTlfdrUe1 
 wFO0fPo7wkyGBrinzwtWxDbd6iJvRdr3ynk8zaN0btensNagiAnl8LXjNsInl9o3C+LVaqSEHYwmq5 
 CWj/RX660oLvrDd4mJa888I8oPoBP0JcJ6Yk3qS5kAW2MUfF1boLUBsm5fp7TfUhmZNYBeHTfuviQx 
 q36bIhCeCxv48kqBJdgSu5OokUP6MoTNBOLkFNWat5ksI7H8/rGQvrXbmhQdUq2Jf5nLpvp5Z6RIut 
 l2nHXdON7GwH/TgL5d2ZK2Hjp6U6qPrqD/CZwBVneuucOSMELk4ELTujDozcJuc++xFr6t5MfVn893 
 gZ8TwZbMTTkXhjZn017gkFju7n00QyE+n3zfmh64YtokxgDjHLf135CAtj6bQdXd6p79moszO+QhKZ 
 1EuvVUS9fPqEnBF9ET82BlQTu+cWgg61CKtyQBYq8jFNFA9k3wd7ZDy1WoJX/G516d7kZdlrPN9s84 
 d4EUWPbJ3FCSePRE/F8Ul8JzVaQaZheOIAEp475XXRVfwZWFElh9+Kvi81KGggOqP/k3rnjgfaprtN 
 bcjuxeXYLVMqD2ZW7WFZyOmIXZIagmN0jLme/SMYqrzEqaXBe2eRm3XBGuDUkWA9vivhKkVJXqOTxL 
 Q7ZMH7wwspr28lqtEtrp2Tzo2XZ/WkrkATfE7sle0GjursiKMJ6z/Q1+HyuNUZ5uLZHm+9S+BCZO90 
 3HqlfKrjVdg56BSj4y91sC/wnyPnzVFan65rhTHXYuj2ovBFJq0nomTVO5Ff3bvmUuPxhKU0/R74sh 
 tc6m3u9rCQ9rlYlzd+4xxmE2I7gi+1YfuIRuu9+jAeqHXV6u/U+EdgaU7uHge5MYepOEjQv/FtHHqR 
 dASTTB82kF8iSgXzxp0fb5HynG0PyIEUTZYzgDDgbScUL/TbwptHbHqVz280m4J27iiV+1mZ9xXPP0 
 QCoNiGvbWZ7iTb01w5EM3ovmRm/7HLq9sJU86yl8UFO7Uk+wVN4Jdb7LGtIO++6m3GQhdZtnxvRYWx 
 niwS82kIdUOcuS7N9EEehfbg2ZzVjmuZco3W8C968H08+pBvHqQMfk8mzk0d2ajnvu4NT5R4/WrNZe 
 6p6LgvX56CBgpKbcXmnKL8bQg27FzWfDjOV7richwCNeve8I+GvJaNwZNog8NkBv9/ZyZZI0tO9lm1 
 V8/No8B6lf/NAqt59tHc4mpSYGAJFrV9nOP1Q/nw1hdn+p2aLPizOCOQkU7dCEHvUPb4IK0q+fWUq7 
 I8lPCzQNxbV6zaiOkBHN93SgQYwXHGQy+M00brKzuoJrtpUfCXcJlaio1QQHYxS49I5vpWEpsIctf6 
 xuZrbjduvRrm3Te9ap0Zfwd/ZpcJ1/Cqv000U89Gfc69M//k7t6p+srRkV5h4fnAyHHBAjxwb6ZxvP 
 5bDQz91s/UjPzcB21WlE/v2TNu5a75lPE+DDuUrdvbTVg8VtlsgSoglRuyQYaeNN6P+5iwun2vJ+JT 
 o/DsD6nEQGcTrwlYHTJhHoap/xmmbeD321lafzyhldzOkIq0BPVzg7cC90/apkhhaZjGDVfL5Dz8iv 
 U7OcM2h/5/qePul7+gA6d+KX2fNG65vsm7Tin2TgN7xuySk/4+6bAuTmJ40Oi/yviHhg/f/BeKWYKK 
 BO47NWkaF83qtBgyjyCW+t6burolrvls7/mLaqObft3TP+RDyqV/0DD6CBdoV0Nm4/uQGIQYpdsfIu 
 BiB+xnzdeBtQq+81I1to7q132eQmo8V+F2Cf9BvmGrtAaIMcV9XiuZwC/t0rz1jo2F1RnfpGTr5Q++ 
 euXtGb+B7lFixw+M6+jDS6lw/KQEmwcUH2jse9xk8qvNYycwUp1uNP5RxUMOQhfv/UvB1EFmM8yKWb 
 3Nvdsvtb2JnF+Z6FH0Harz2yfmbl1T+9GH3yHmyg/XQjQckLcv7QowHjV/P0NF+Pned3iACDakqeQe 
 HCUG46CqxjTX8aprhrcVD7uQnO/TEGTP8/zyrri4WNcHzfZUFh+5xN7KPRH7tTHSvxx6Xn750sIMf3 
 YNP4ocjXYJowY/NUgJhdWlatXWZbQnB/FSlRQ/jdczo9lBHZX8rDyXMNW10ew0fXlSRDeeQhJr9h0p 
 qu2pOxvPXD2ykWmp+WxVcCGQVicJF+eXnf23Z1ms/2q0yTJQWG81tWvF8L5IfeoVouepPip1iu5xTW 
 GuxOik3J13tssJrdMg/SN+ic1o0yvqugwgrhwTRkTF/y4E9deoIdkap+QyAKlzWNDAWmhFxfqj+pci 
 dUmLRDV4pczCA9l65g6W4Ded6MPU6kN7SOtQiKUreM72k7JiLv9nA7CXu07bYhH8oqgCzutcfmtgKb 
 cwXGNQJaVUeX92Hb5z3uk1743xoqpJTW58XqjVpO6t/GEv8aXtLU+DiywGklW2V70PmXUE/eqeFKQ/ 
 aV2ecjVxpvyEjfLMSCMIoqpLSv4Oj5SXXgk0hmNQtOk6cCnjqIErnEI6p45Ck3sTWGC4DEumpwUtlL 
 QidqPwNV1/xmFv0MOym5XxPGcJfTE6LMKisfQjRn42vCpA4oNVcRolfRGYD3Ny0ZI8gG4BaZ2VdKKk 
 3TV8+G5V+3XElxk/Ygah9KYuX65lhzAJ4HNst53mZ5afe1aLG3zZMzKWu6EhfBXFuh3WwjtvXJu6Pb 
 Zjfm+t7i4wc1PVjOx58ln5dWWMU4lHvIIGOUncprHazioEI7KIi7bE26te3fkc2vB3Zio3DrcKWyot 
 FJ48kWf02bE7NAHfaZbhGvgSLzgpn+BDnT8KL6ncGNS9ob9nn1lIPtDTB9fvdNoad9OYt8ODUrD84S 
 Fzngy2qaEepCyPwZwLKdp2gv8j9JYQlR4C8KX5m3VnRrin9oybsMYN+YnTBzoqyM6O7XzniLxRje77 
 K8X1x64lY0SvVb97FJt4rV1Gw3CdGd1oMTsX3SoAMFVrKYUi61u2nc8qk34DnlTLo3HlDxn37iNKMu 
 npUWX7moqvEgke1H925etDkbd3zv+e6HxcaXt9z59rvaPW6n9FAczetGZGwP4T16nquWTNfXxWVyq1 
 rzVvHZcKYE22+2isp5yzZvjGXS4mDRkbNLYHCOuSVv7Em993lvlBMANarbvwh6z24y+1b2MQpJY2PR 
 T/ClrDtOE3vQ7as8e+/c+mzOzRUomGz50N3yEq0GMTXZst/kRocVziM9aoSNP1u/3Cl4cQn/ZX+3bn 
 +PhBwf2WpiGt+GgWXvIAFQ7QQBvHoBwOSPZ3Z7+LrE3wXvFFyjQCsT+yXGIyaMQURrSQn9eQikI9oN 
 oRNWect2ZvFrrR3M03VfWnL8f/1IoK8/rhrOcHXfQIf07C4a2maG6+Zhdf5BUq7yOC7wGoQBCHfgDr 
 FGztZud79NVnABdo4wEGj4M7/Cp3PEbj9YaYyfFdmkVfywfTcoGWtLAnP8XV2e6sywUZOtrIYABjIm 
 iIgRQFMEBFUQG8QfiBKiMoiI4XHu/Xw+nc/oK2HHXXms9plK1mFngdoHdFHUkyw1tdRyr2yf07P2Gz 
 PUPrTs77ZoM3Fr/+HmBeYCCh954yJM4ODpP6tvmDKpYq8Vz4X1X4hPdw+rnz+G26mt6Pz9eCtjMPPa 
 q4QlqQZO6MeL5ZNdZkCPupvZmZvsGAs36SiaQ53KXHY5FH11SErfqrtkECT88BGCLDUxXBwRPjEtFr 
 qzvr7XrYsvesr3Elt6Zg75RtpyTq7/6sT+jkZXPlK0VNYty8TncH21Y+JH419iK01sf4hNRpAvJOJY 
 F8+ZmvcrIYxP90E66oSEejO6dcLEWFBcTIwKft3YdX3l1gj+VQcAQY3ADhepqUr1NotGpu/22WbQ6f 
 rjV46K2hvVNH6VGTrdFeCu10cCfB0ztdlD2ScTeKWQPd6TxUAYvaypB1nf0WpP5Jv0Dw3RKDxfTbCN 
 O5yN9YGC11GKi+WzcaNxXwXuMtM9gcis7eq1PCIku5NRpS60cN3tthh92XfrWemrrVRd8KezreANcw 
 7FqI7DrQSzCmJzuHl43f4IvH71HHMw8G/+j0OsSuAxaTIC5QwfYEuwkbS3/NO0iLN4drG3Hz8rpxfm 
 wPlUgI7vPyX6v+9HZeOtox6IlzHuPI3akaWM/BGaDys0TwWAIPrCXXicT9urzfXFTbD4DdUt20PMm1 
 HRcGUlzwpqewe/tSbF/P3OlM37k9JBux5svh8lAzPU3AjZhKmp5//MjjIAhy9uHZH5hLzR5V2HOD/f 
 N3w65jTz6Ul0yXMWv0JGSHhm0FKPt8LvZycvwNVkfFYwlODq4tCxTaSAu+T2M3/JcXvYFdkC11NmQ9 
 tSZh1aE24mepK5ySIPisKlwp+UicguQxTq69tJyAji8eB7E32y4Po56pRrgCWV1nHNRt2ZAFo3vmpm 
 lp7ZCnQnsZtdXve9+KI2EXUlE8qn1waZ2sKiV4JfwcYBFp6ASbBfdI/Yo0PD9hSazf6OpvGn5EPdHl 
 aub4XFaLBB//gAxMmuvkk4fGQA1tmKfPYqOCQPDvQQG6bhDPPPw1i5LcHh4znrlaJBYPMZMr7Qy/Qx 
 46NKtzopkLw6/IDORL539JsL4oT8TfqodWB7ZX0yyBGMwujYAbqp4Mq/JYYr7N+SsGoa9Hpm/S+5Ke 
 8l2NhPz6XyucNbfo3j8UEfgn3Nwcqxd9BqvaLfZi7tzq5G+rhkqX/ZOsli0zEdbOWIKMF7+63ZCxml 
 9gK9mYPRYRn6YEGsAEvn3FgWLRBO33csXUe9u4ryalfrbvSDT0wExd7C4Vxj00njKnDRQlyKyfyeNp 
 /7cHY9LsTmbCVmvtnJMY3vqoCkhmOhhOasjwERFGGRN3ojWXV4FJLNf0rX6PTGLWBQaqK4aSX9GbJP 
 efjflC2Vf4+B+WX98mB3U1Kz49aad64j6pL1nyFF9Kl5R2juevsmPCW0XFawBTFMHxJ7XpNcNRBGc7 
 KbK7og+Ju/K5ib9ld3I4w478fBbMe4hvSXxpfJYb9q3mDrZStAZJ9IITI/30vsY3g/bOfO0SwBul2d 
 2X2Y5Oh2jE9v5ZHf03qU5qPnCa27YouAaF7+3k4AunW1lTpzDljm6zkGt8zv5EDLk16W2mFWIlsqTd 
 GUhrVzxj4dpiG30VuwZvlVeNxWai3B8vD1P4UToWf621VRSmDX6SBey1+/7MGgT76WE3E+sdCPh76z 
 p9B/17SAW7Elc3Cf2zjWYw7mzaOm4NFeaZ1YjfFafF9iJ2BX3rXrOHt8xQwyW4iCCo8O7NPlr7d6Rw 
 k/BdP9AyqcBbGIkupzgw+V6BPGUTfrx6fMTg0ZAeS6XEaosOgtdUDRL/3TjOozYvcpP9vGlPWIwxDl 
 PzVtjVik22a/vPozcU1vt0UweyWx/cyg2I3P4DReX9fw5/cVKexrWh0l2rLhy90D3+mL1nE5mwuuat 
 Lg6+wT3LtPM4PYJCXbwl74m5lv6UNhvhYxmCBC1dwQAD9zIJ6sc0zkVx1oL++ZYs/uy9ou0bZ3VI3/ 
 a7F8ti28SmrqGhqPotmWDhBYxjbXfZecrHXZgWUeyvvar1UY1dHYstZGf1YGCpZUr2e/M51Rrn1HXM 
 LEqttDvUOH1L1nWAcexiiGqWQoUxbOGpyeXb6vk7eZ4PjhO3ONuNUv+UO00ZZrUVFKB6AStu29DaT5 
 GWHBpfycS3bqxCzn3No2S6e3xIcV4PwV+HGbHXyVDm/FxKdOfg6RsUwA1HZYfkBcRanJwLjwej3XBf 
 C2nN3z33vbhct1mdJWGllpMpOlqqg7ue7ofScIs2+46q11ltt4MeJbG7+sa8odrUyFevbJrfbW57xM 
 SW6Yt4TzbesHD4EYXLHD6O7hIiMjNs6iRBnaU19fDmXq9rteSXbXbh3n8jv5MfEqczQGnB2X1h5f6n 
 2PurwwZzXTlro0/yqq7QQbxE9/6lxlqvjqDoh7bz9PiY/myfiVo32s52KpnDAIEDNLOcmy/6zMDj6m 
 diEAgsBarMRZwlw/CQeWhVs+BqhJU1WzhZAIdfBjlIP7ru3EL9vsopPrnvQFQ4OodWr2/L9WWG+6sV 
 EB6FJ2i9swtTQr6/mHeXg+ng+ofwXwmniat6uWkD176kr257gTeTN9Gd6J+ayc1VwqIsMd2uri+h2Z 
 v3q7Pdc5Uz/MmzQZDVojnSlcEh6ezv1A4pccer1ss6z7aNdq1quE1cK5ol7XXOPjqONH+wSDvHFyfg 
 X+LPJa4URtvUVH0X/wzusJR6wl6zv3ggreK8mjMMEXr2Sfss8z7kDetDBOc68zS9VY8J9C90dtiPy+ 
 Rf49Gsi45Vn10Jtt9w+J+O7vyKOTUnlUDs4aYNw37RH2lH2Q00BR18VEVQPtpGuZIRqCKHLbmss+fO 
 IiRJW0gZhCMnRhVRPnDZ5Z7cKgc23D7DmaMsemBbMm/xi4Dif5G7x7F44fAyvn2j3wuzHi6wM/4gMu 
 26+OmdSP7l1kYNPxpqJ+c3gLj1mdY273mYfXM64di/Ives5lFkA04L6bMQZ2tr/3VFoTmKNcq6PdMv 
 yTtXpe4KodYzCfXg5csg/VKKt3NMAeLzeL6k5vJ8+QPvzjcfNOaZNx2bpNe0ueyuqd6e+GSrBTtHu0 
 ZIn5odEj8Wcqkt+jF4OtAd9Kf+gguT7WvOgRf+UbJrRCh2FV9E38vO+6r0S3qk0U3Kvvqc/KOrcoJM 
 ZeD4mZE1Zmidxqc5btENo69XQPV9Pqx9Sd2q7/U3rqCZP9+hsqWQDdPK7+TVLrGQz2/uvf34kp3/Nm 
 s7/Cr0advtsILtdzX/43VXkFe654MtzApvOJKXkmuQHj2Zz1B0rsrc3PPMItwKLHNXl/0vae0xZrp1 
 mDuXIeiN+TkNnskoNekVTRGFN9bbChI6N/a6wfcIm79xDjQOXMfJg1z2FsG+eCDVT74ZbknoDW0Vo0 
 ghMKF/BLTDeGXttWpmo/Xcj7c3f70toLsf3Wpf/jelgVUadTna/oxMg3GfjxmVUJKbumO9eDaR7zHc 
 adr514l6nAbz5jadOymI+Mo5K3xn1l2t+/RLJKubxDhxqBTyZUrnxbo5cDr9zXVyfgFmS5r9OsWo/Q 
 zA9WeNBDs2XvKA/Xt5bW2i8xfvwb3OGAOyMRPqfGjNR7geEg4+LqrIx3vqW446In3xG8UNvnDQNC+L 
 qO6n7Gi1cwr8lk9DT9837pB7C9jzvYcRzwFboCLsxkE1kNi4gBRSrqp9VH6k+DB2kS6slxAMRVlWP3 
 +cYVnVprWeMCAg/qE2Hp1bNCqITnXt+XcDVISCacVGodaDn2XCXNHM4rblvivvBiRgC9WXSGH6qPa6 
 qzRTeqkVh2NqTKffQg2mgPnPu7xKx9z27cO+iXgbxYKCN94wmgx6uy8LHfeZ2lCOun82fk5zaDBZgP 
 v0WSgZn49bEeblzT3gqZFdHc5KhD73WyQ/oWC6JF9jHOY1kXvL913dkOc5EHkJQ0sKK/JgI27Z4kro 
 vIYfBup82AXSJeAdnAaX0yuxJ3NYHX99YRr1k8oKVvvV0e71eo+q3oApHGqHUo62ZnU/q0XEtWc0w4 
 cfZ0MBeu43UQVb8lQh5VnD13/9fWqIreTKiWLriY6qNQksxH+OMl11UV4X2rioMp3s47nV/YMzEUH+ 
 GG0egD+iKl5dVk1pivWkajJrp4fquYpneyWeyOLly5m1ZFvrQorfIgrKd6bpntEo9+Ql09P2HE1nQj 
 GstERnlNzvQrD+XHbxanEn+RCN/atlj2i612kmjyiLY1Af4dUC4hE6hTATHV58BjuiBphKkHX8hbyU 
 MPzoGhqR1Y6u9RuMOpitWrbJG3iFxkDYvKlaVwSKa0jjNvcYdCtj2ICLQO90nbDamUCONJ6tSRVcdS 
 bPMTm4HGvNdulC3Mke6b7XRBQfhPt9MRP9q0527bpQ/XueziFe1K/c53q1cvwxmNeSaHJslGaUXr3N 
 ircmndCoz7jjdc9B00eo9aK7FX9xue4tX4+KmrKqxPWuE7YL//ED2cfK6mnU+0ae79SfC2pB9Pq0nc 
 G+fsHvLr8122RTYexWnq3f3gw9J/sX7rOm9fbJM3bdb+mHGdHTuizakrFa6utnfGPA88nBv7dLDoBw 
 x0Av4aniME1/BVs+Z8JJd/cnAmvnYb/scBXQNaGaeh3rC3T2QRrb6Cdr788LidKjTFH+r9ZwZIW1zK 
 nGNvdtjQdEqfxG9nvl0a1NYQeraQ8y4fald2C4asGtoqvuvriqVsCW76t4vF+T5U8V+WQzlJ4bCv4L 
 HeoaQyzcMaQWvV1X0g8pSArtvUNhOr7LjIEtMEVv/nbzEh7bLz/lM4KLp8UrTH+ONmYON9LFl6wUJU 
 xsvwyxBmtqp+yj8serPv4qvL2YOS7XNS1/uN9wBOwl8MMTj/Dw+B9NJUR86v/sdSuenjVvXEk/URk7 
 X/ODzQd1Gt9JqZP5kTdpqyG0O87H3825lD0qFgIHocORkmX/Z9vfHYplwpBnTPbNMfvKmZnQQrwaNB 
 Detw+ToqHnP8xybn1XLnEpVYcmsfHrnF3nF7MYE8RKYC0MBmM9cK7o6X2ZbjuS45Zvz3hgd7wwiow8 
 leT+fZT1yF5kWfh9RzjP6+R1gCTCI/WXEl7G852npLfF1f+5hLMq+u3DK/84TUl6n/Y6kaotPnewe4 
 Lfj7ulUWk0PMrU7nFmiAb7X/jw7rC+1jA8+zVd7rWuH1ovZhO523GQJHA7WgKzUc0p1q7RnaEHvYXY 
 6XiWWdyd7jvOmdAvN+JyhF8NHtz5USd7rmOLrj2aXPB5UBg7sCyOldN+a32YaYHptGL6ZYn6y15vt9 
 2ZpAwbQRoGB928BZtCEjspdtdA+9NwIuTHIOzXqKIuxu1KhA3hqdZ3NaOUgf9eMu1aw6Gy0klUsFxJ 
 RrIqOvb+6bWlm9tyHzqjbpIGc1eJR1tHNAnlu36jFnYgPaT8vMU2FHy+BOejtk2QPWe0ZPHz+mI23a 
 2wriWDeGoZ7zm0IFM9B8Zmz0JMsh149Ibi5ZcLsTf36Me9uebbr7bb8YF/5BIr83i1e9OrParz4n5a 
 mCVPvU4ped6xsVVyuGfQ4rk1nOsMfBuiGNshvOjNet8u4LPgA9ytwrRuxqffPmiTq7uWbyqYnUY79x 
 i3Foo924PyTVYHd5xkeLI49aPRi2g3gA7sx6vwNs0wYTwIkSXTbe6xfetI5g+qG0HulxOnQI/Qob2m 
 BH0TGgw1We6kmpdw54wLXhebxdEQnVqF9HVVpv+tMcv4sOVbD4r1QsLoE9tXFex7EXO2s4R60r7HrZ 
 V0KnNVMadrnWsnXmqqOsyU6G1iOiMGlo31JZlnlrseRwK8Lr9ZEI/rrNSZXQHn0iKDcr3csgsB8PIa 
 ewOyXzVanTfVmh+IKvn76kQvj6mN/uWFReVPnDGoD9bUSXRb6/lW62zWtoKzPqevHETrje9HD5dsEt 
 NKZfqCl9CmO82w9rht51u1H7nhy9TF+XkZabS9uD73YGZpCzmej2uTvsTv5i/hwF33gjhoXOyjUWg0 
 mzW+Nzy3rrDB0rO/7apNn5e7/sqSOpuw26XL5TVQA/3gNCad6THYVpD5/m7R0/QuLrYPBavMFOyqGg 
 1+mnTX9rAAAusG4S6OnJ+3n/mH5Csx+yL91dv5cau8Wd+diLHvnTk021o51vkOJimqzqMjsu4dDpcw 
 9ikxSCaOUO2TxtoqetHxRaO59L4HBRawvEhQcsJckEnV4Da6fUe7xKpZrbK1+H+bEq3cNIggzHlIzX 
 q8Rxb/u+ow/fp/HTfpUPtXtm3Dl06HhKAXZdUqLerm40tlWHTevIspMqsCPoaFHHNhtcY5EWbmJBlN 
 QSxJ0h7eXNxow6gyipLF+q5FW8YI31mEz8h7HlpH+zNy7lcpl0hJYtWayNrDa4kzrmlLxT4zwCGH9b 
 85P4FhlZ15SPyhtfyvESrEWGTeS0g9pkX989GOh/gGdE2Li8VuUr0O3tNfuoZrIIlKKJy4pgIJmM1C 
 ty/9tsbMmCHTfomOJGBK3nTvk74YR9sxTRe38CJAHBfD+9RE1pcDWIDXi7YmeoI7/gcgs8ErEimof6 
 0Xn6eI6vxM/rcrLNKtiigoyC9Yq4mI11ojvID3q8RElfODmhwaUKnlB+wvTVfDB+6v9vCpjE3uPfvi 
 49UcjMqpVksTNRnS245sH84nDmke9x3l7/wDkjXYT33ey2dmJJa3wEkcmAPwa60pWs3Dv3OuOn0yQ9 
 Xte+6dt94uJwN2m1EwOrJqL9u19fRyAZKKrfRff+mQuPLbNnEc/asexEasnLv7rb35fKtlQVZi85dE 
 7nRY++uDj/P19QELp5FNk9N0XoBgsGwSD56xQi9GmSVB3TO5jAxrmyG+467zybyerxWrz524AGr4ZL 
 GxIFi80CZh1WQ3r7cO60Env58UMV3rQ1fcKWivRD3utcQsYyEYwDdpcDRrL5so+WAudBApSo0AyMn/ 
 sL0ZXKS6vR6kB46w665iH/ZR72eGoJEY+aA/7Pv+2cxm6jvW6h33mlCi5t2bQ9sVghJSbIqVSFmQon 
 beovX5HwymbyX52LbOfM/FcWXUWuaj1013tcDl7WvdpZF1u4ZHzK/e7q0XtqoTNfdvm6+e8b+tOwVy 
 8d9gIr97SYqRshPtgtpbO5b8sG7y+f5+Nv03msbbbCjTfRdeBNEUw27gd9NfwI+bkhtzMbigunagPM 
 0OxY2eoVqJ679idbbnmX0hlqMtNthPVClWvwJwx1rIyDRZXZDJB4LDyL2R999S5ko3uu5T91rGct4r 
 95LtlbiHACDtcipMiq+lh7Xl+j4Ab1ju5sN1gRI1lvrMBT4YtKYSGYnxr6g65xys9Z5VwU3OVVez3m 
 t3du/K9KMnzODXu2094DzqrOC7cmgf9wsTgZqByw509k+H22U55bnQ3aHt0bhrBgusXUFY8cfhFLix 
 qjbIIRJOOSciPGnwY0tRyN3QkRd9k8bDu+r/bwwuJBCO2LjzkHxjTQEQx0OyXLspZ1Ouy/1vKYRGnI 
 Gd4tD/Th6dSsfAt6hz7SrDfsUOIyfv/uvvpxIt+wZq5m7vcQZ9JWc52Vo+UQrcksJRsUHUZzJ7HQFo 
 OhWm6I3J19fZvbjPqe4O/Z1EesHHAdRHSue/B82Y8VpKPDUWOCOdB0LYH2l01ebfM1fr1aVu/b7zn9 
 t9OzPo4oatTF0PuavA4lS4C47eY4DMSuA+Wgc+JeV/GhKqEewA02hlI0Gy916tfKeGy1jKjB//rRIR 
 y0XmCq/09LaAOSYVnqRFz7wXwi16l4pVaavZkiKVlUNNlw/f5JEpqnrd7s+zZbVVezsHmlI1LUzeIR 
 bn+gpP6rNuro8dqzhOHsnD/bUnchNIkDnM1l7r0hN86F29u5alpCsLZnefvMFE80avJC56qmNGAH4W 
 X7X21e9mVQG6ww9FJuTv5Qq0fjF9y/759d9R+s4gvRjl923CWOKL8QxWl0Tozt0/aV8rcWcM3W6WF8 
 TXy0FodVyB+3+5915A33g0js7BmwFHd2/9GY1GPlDPnL4h3c2cr0sqgyKjaNoX3NA591nyRY+hGbId 
 flN/viyo1mGy+dWcJovWyt+YgdbHVUdLXFv5P3fhC2gx9DRc8KHdJx619Zg1xKdlo4eu7dItklusGB 
 OQnNxlxpED32HTnFUtrkzRbMjYXGsfc99lZTS16vhIPvgJ7UpNMspBjEkzRTDJ0lhN98f3LYbDp/8n 
 OditnzDd6E+v78T7N1hfmM8eSpzv2VdOzUzmL1S3gXXf6Htpq53iVO/Ve4q0p03UeHdY7ZGpVW//Ka 
 Ehni3AaEvzSm9nhbMnbbBU8vCmYxp1SN8Abz/lPYMRvF7fAlCETm+h0ntvEcA57QZGIc+1v9+LKrDo 
 XAT/5HlBsgz26/OVstBvyvVqjNtdO9AQKVVcR/uCgq07+HemHub8iYvEjp7JtSLm4eVGZrmQNrpLf2 
 1FXbBEabyKePlfTJQXMR7nxCkY50Uz/+D78fyeuvvlejRbz/9drGAlyE1yVS+58aKd2hUuPEyZdv+1 
 Aor7Lre3F9yZ07cBg1PWfBPXsTOr7ocA0f/RVImPeMqKbe6HzYduNOofHcpuSj99KidSfdoC4PXstM 
 REkMPPhcokB29Qcif+rYqtGbz+yHuIeVOHR2ghF6h/JZqXrDHLepi6sLbdNKDYb2WH1JRtgcTcrgFj 
 r6qdBuuPXwS+ylDTZN3iy71Ajskdf1ls1AulI7PrLl7nrXsnOkvWLYBrix1iJ2d07dq66I1OYnI46I 
 eF0waPcsJCH57ldshSCxAc2v1xTNbHnbE2AjmqxI5rn1uDhS7Gigl9F3/6eY99q/YI/zIEnUVdw0p9 
 A7lrBc/S/judwhAEFbJo9Drg1dD0C2qMeYow765y32qHAyolCdXOplb1gfA6u/NdXm/7EAbhnyWVMf 
 LRFt33GB3XKcJ+yRXILwe/OZ6ct5ML4x2JEJM/OZRxd8YsJQsYQhtCnJleulu3t2ilgz592W6IMAWV 
 eGgRir/8HnwFuZ/3llzV24gaH1djovKfqDddSgDaPNcYBlz8FKu3jivV+/yjT6PD2DgOY3VZ/u0ynd 
 jNp2Tmy29pU8xuChPNbi9BOc9OXRn3cno7EUOvfgZWK1ho9yRqynLa/dztjqHE7zxza3bXFU3G3r0g 
 sfbP2ZkDbNeYtO81pl8IMId9p9TdrJKsS8R3eTJZXf5XH0enibCukLy+hWDuFYn6x4VztB+U/YxuRv 
 Esz65B7LXWElts3Sla7C4HXtyxYT/ntBCl/+M/jbd6sfZCgX8ZnKD2Z7Uv3k/zD8rPK7u1+LihZ4T4 
 eLr3fu8EfJf/cxjTn5apdOtp21X/VcjSA4d9eIuxC68ui6tXjsKHjcPbvyFasfQjwRIXY/YfcpVbT/ 
 u75+Hc1beTz+X+VYtDUBC+X3dmhRZmTaG75Hax2G2EUb5vLq7l+tHS4q+iTnEkMfK6HSbdtsNxHF/a 
 iYssl9WOrljZ2TXWFKPNsJxJa7Oneqp+RelR8eDWyymIqlxaxJDj53Fnnen0VvZRXALvnF9xqxVj8B 
 0NimPGys4emNMq10/9e5QCOdEe1cLA8t7do0p1fuzJ+H9Irzq93j9fiO7kU9kh/mDKK4DZUULniRh+ 
 7k/Tjp7YPq94dMN7o4y/t6rVw9DuXLkNP1ae/f6SFo5Tmmr6Rxn7OQccLnN8IgeTzRtchm+mux6Ast 
 NeOAHRvcGzspdBEySv/vWUkPg1+gp1HixsW61kWbzklctk8yZbi/4n92et83/7vZUqQUk0QkwIC/V9 
 PPpAXsKIo6q/YVIfPWtDRd1Da/NWaJJ4Lg6Kko9JmLlS9/z1Hbyw738uwnsGkBLuH0yXhGCEht5amo 
 7Jqg/xvFjMfbRqEdV/qqVhd8LzA4dEOzT4bs738Y/oYeQC0Ccw5lwK+yOlfE6GIzvt+8z2G6qsQyKX 
 naadBClpdy8LfJEB/vxna/U5Ju8F004fitB1Q67ZAEMmOpYJzZZisI3gUGQ09nAXuNScEcExS2AgZh 
 eW4dQvrbm11+8j5efP1w8X77L5Mwp96f00xLjzndp83+m5UVpo24fTsMo6iD/37Q8mtvvPnNOwY6Dd 
 1mJ41p1XjyRLZwml0u+28Enf9o4OqvlxnN1Jj0vL2g5demOS/EmbV486XH78einlf73bk/jAapiAyb 
 /c7enM2dcDUa1NZ4h+8Zkrs3mGxt2pqVwUBGiDiUj6s0tP3vF/xwruMztXtUnK4wpo19VnuZm3Y63e 
 pDUgI9Z+9/dnnL/+PmzehBCj4f4skZlUs5m+Anyn53yTFfvPyD9f7s91xDA5+a+rrf8c3I/0FxUXIL 
 rjEbI2SeHeRS0DJC8VT3tSAEI9SbyU2jeaPC7V1f7/XLf7J4Gv0mN9LeQYU0QfETQllgBvMFscD+fy 
 mU4PRiRAHhypZi1ShoFd80q2Tmj8yRIizWz7zVH59s0Te3Wp/qDFt+L9dyZgUijxucxhsCySP5wS3h 
 A9y/RQSAs3LYr47lk/XkHSwGETbPyEL8/eKFIybc8Youh2xwK+LGooY/C6/ah5+LOQhDOvnu+PtHVP 
 73APR9/1iz8nYuxM7d2H/EViOc/6Jd1TJXuhxHmeJMfyzLdYU0jftqS3Tv5bwF4cavSUfbwvaeql1e 
 Cz/vH98pAu/1ysKzM7pMj1ynyijRGI6ya+VK001Cv5zL1wWQtzGuEytkYunkkSx1tf7jXqlkn3XIDS 
 Vl2vUavxGrF2+amrtLweuJ9v/IhVH5GONyPLlQV+Va076N8HSpnNrbGtTP5+Etp6qVCpwonKcKmVql 
 /k8G5Qo92g1bjdlYkXdrf6cGwCPYYprLFuV4VFUSy+kTVU6reI7VxqEL2mQoDtiTz9Mg6TDk5Pm5b4 
 QvpfX6ET5fjb7fLPut1+LqYkNuzCHVntIeSUGL9iqACtlmmfdqOum0BaLeHy82kx7OS2prJ0qBXfz0 
 ewxbolPeRvR2i2wwiRx9xTmHnG6jGjTc2aDayW+hQ2O8twXvr2Po8j0mDnPpe9zfYvTmf3lWUSvNcV 
 ulz6FbHxGQC1wEFXr5Ztovsd5eE/2JI+NIL/liv23plrcpwVbK1x6DGQ+oSCIEWJ8VG804+X4V8rR1 
 bft0OihfF9AoZryEQdAJ9OW+kwra/0PXdHH0NjVj1y/lfVQgx2flEA/46xmU1X8SrPi8xmdAICPSSb 
 m7Uo4Vta5+BE3FudVLvJ/DuLo6ZprG0rV0bvkezkjeeo1p57O8ipr5A+g/ySnioSZKUaN2NzFJfgdQ 
 7T40qx9NEP70xCT4NS69Koc+SJ9l8S+xd2ulJg7BWH8kdwMhcemR607dSeXqPx804qHazOrlzxxLUH 
 PjgiqnHgx2IZ8dXL6Lui1H1fdrWhrywGW0sWPnLHj/osG44lXu26h3AfSqOr9XMYGuNWZzdT3cG72u 
 2E9RuK9vj36PGlVtE3M5dFJ9VbzwTsS1rnFbf1izEX41Ej8bluxjlil+iOx+rBV8CvlqCNEfy1WYQ2 
 Yv+E4I+DHjDJXQpVLWeMpTVOVK/4fvVfkrYNt6oyJ8WVqFfhWrh5HyFOdniXOu+9vk0+Z6WjsVI2N5 
 cZrnDindmd5iSaqQw75bCNwrczs59Byjn8U/xd4IHpuYYqkaXzu9WDWe9U2S8p31mVO1oT8FC/AmnL 
 vGhQi9RReSk1TJ1qYG272wKK/7t9EHUr6SOo4//cgUpzqorcy1Fe29c1tsDcEtow55zq90HFNmvozv 
 +pwXF9nu87JzPDxp9eAD7PivXfWkafAmjLYd/50FM3DH7iOPissPmtLIbvpEZAla4hnTZLOjDARqcP 
 4S7cZk5Pnjxp7iLeGHvtipm07WZU1RjQDqXxW1xQ0/3yfnAj6/w9tCk5HtMTcZz5VPXwdo0V6T/7vG 
 qcasDtf+Cb2pbM6S5pWBJtXYRFxH7TBfckDL+rGlM2621OyqJ+l2pXPPt5ykXHUnsUZtWNzca/L9Be 
 WyfjJtaBUi85qUCcEz7p9RaJK6WSkc3PPpZ38Gz069fJbb0zYXckTeB4ZOierhPXY6Ktckq9JKn02p 
 hNRN1sBHqDN3ZrFlQJM/duYlkIE3yM76X0afE/HnmEn4BM+NBVsNRPBsT+RofTcf8UNtUjvgBLSJqb 
 47BsIJAnCa5LmHcThy1ZhZlMvluAfpjabUtFVto/WNBlDH83KbTdx+e3FUxPC18x+xr5HS/5hk3eJW 
 J/uq4xjZzBjIu5CNmgnaXof8wL+v2b5es5l7z79UxHwkdzd6tcLu98uj4csQcTnK8vGn+RXCtAbTWz 
 82sshns7B2UNJvOZV//zKkl/1bil+ksM1n/tB/deSt+D4r/2891DEmngtijefc7r2z3R3xIWUCGdEv 
 hWYW4jCDjnqOI8nXCH2yyXpD3xbjTXHWz4H7Slwn3bDOvz/2yFoM5G1Y4Rr6+17cpQA2G75S9yjbtW 
 FZPnLaxanpcE08TBw4nfmLO3qP5ox2+h4fjuLSnZULwzeZnqqkTyTU4q7esKFYbh1r6pAWQz4dbT1Q 
 xafLZNK1NYg3sUfYoAEDcvG7zVcm7z5mZ6PP7A1zAwza7L7fZZuDGY2nwpMrBsD0/aeG1cWGtbdO+S 
 KvRilg8UtepD553+u/DKNUH4o5L7MYm7+l4Wb1dF9x3Me24A+fVXE6Bes/uPFu97huqYVqxsqTFLbK 
 iE3DXV0+WPF7o6m+9yg5ncNtyuZR7YPRF9z6vNi4vAt9wDpdTGx2vlnInUm/r4SLvr27uh0xK0ckGz 
 2vgjytXeQ8V1Sn9FHZIk39HLaSVzS1mdeUlzcDKG92UfkRjIPzJc1rwg/O4QT57Nen9ERbaPj62zb7 
 5wa5U1ZIUHYDHtZouEO76o1P3vptZmZWECNSqTrJmLBe39twiX34ptLN1jBqbjZDB79BjR6hlQgI++ 
 EzpwQ1O9975MM8OfxV80DLqPH3M3SuMNd5MUew3gMUdDpbWAgXy5NdHUt4JsWVYvNSverJO1XI/TTO 
 Euwm/eNwa+LuLcZYX9fsAuXNi9vu186OZwSujyG9pQFxGK49kkCVQVDMSdb7D8bkS2wNrzK86+ENDH 
 wzb73WqvyMCCIvbL2tvwKr4ONTlZLJ5jvPNnycXW1Ld22d7nvuwNBm1C4N/6E8Oq77yJ7Aijw2k+d7 
 0+a96uCJ6d++F1trA6nhVuc4mhzMS1yun4PJ1IyhfLU69PGe0CIHMGnwLfP3azdjtez/tme6lKJpFp 
 bE8mLPTOF31gxUs7NaCgm5u5bh/2ShW1n5k1csLap2fPz889LZBvh55OfdFe+0pKHzl+2QpAbq4Pg4 
 32popMFO1ttcOc4GKH8lKkoOLQLJvNkUyqQTV5sI8/kWZl5dWYKYzqXCfaV+cb8DHPd69OGv7re4BU 
 DUqm8s3Za3zY/Z912txmxra4q8RfxtGe+mWoVrc9gsq7PRmmz9+4psm3zyyYzdrY8xCXhuhzIl9k4I 
 CnmylRkk9i51onPt12dUUro1+mxGatxrcFUVEaLHEvb+0JLzhGUAKMKk9FsjI8tW5GFIjARcuV+/AN 
 IemGAKTx6GJEFBt2Rxskdr9YNvBdYdCR26hL9L1Kg2l7wvCvt95G9VqR+8e1ibVuQ09ekFZew8XfWa 
 rjqBacx4tE2jtqGtM6tjDuLYZkU6wuzY6Avg+2kAdt6kGsRygZQm8PJSfE/Un4zgPwfcPzUnFQNZ0b 
 rU30flqnQp8uKVrl+8ciAdj1wEGQh1/7sMZexGa1xE0+LdpgJ5FF3ymFD8JXW2wGmVVw5biMgqCNmc 
 GLQbBRsWTm7nv9Ounw2xXBSVqqvsXfUOXp3QfskL9caVuhgpNnx1C7q4sin3PAKFzCuuKNPiNvttYM 
 qWVtZrVwtlhKa0M+FkLcXcsTBejLl6rDor5uZ1qXf1jMdtlLufCM7pUZnqvQU206fF6pwZPENlsmIf 
 +M3N1P0zZNZQPkRi5akHvfl4uhn4wndWCo7jtxLLbn9jEtOvzo8Nj3D294DoLMlSwjt6z9h71s0sfk 
 r3yU6Gr5By45uj4gcUDdfIi1pPDPnPW0kVu6bIHAE/j8SJagdxg7qX4UMaPWqG5t7I2RkBXZnjgq6o 
 zKDdwDNorUEuzHis93oRzzug9kXf7stRtUVOHZvl3TJh3mBPmKWO0ertb6za2iT7875wcnnZ8Kh5no 
 7VENskTv7ZZUk8Ho6EaTO5UrfNYSz1c68LopZoNqGXa3EXFUNHFCsq3u1P7pLS6UfUm5XuTO4tN95t 
 2dew2Rt3EarPP0xY/DavI6gsa4f1nDOt+IMkeAq2TZ3K3L4HYnGXLOTweVKwz/JtSW34oxESE8WzQP 
 +7LD4Pst6ek0VKFS8t5JOn3PBGxau/cqs2HQEGv5qkyad6hx1cKGvVvx/aS8eZzYNPgS5d1ijwgm65 
 RamFJeQg1Skvzy5sNsmDEVp//4Vlv+Dz1UFDXclg4fxHG3qRIae/bKia/0kZMz8Wjox6NUc86fWqeT 
 tG4I2Xvvtc1zvXFMS/ohBHNWddTfHJ7NQxRvi/hWd/zh2vpyTWVV8XGOgG42evHxWV3Uv4Q1R1+J2/ 
 c3N3xZ+F/fLoZcfeMTMb6jV7U4htxm5NKTVc+ekd/In3W2jiij/gY6LXbeLIbwLGeP6LK6cKJnfEcW 
 ToxoRp5e4BevWTvoreWm5+uh2HSodrRcRitOocJUp6NYHnXrt2JjpOxTU6GlD4hwx0+M5zF0NzIUcY 
 EbZ8ZCMr1ZXgL6Z3qlalU/hp9263WmA+2GXv4Zfrr1zB3q+fpJ0EfC7idDvHkeO0uOmgo1DcsjzqrV 
 B+VcMDzG7oj99BBysbACSvpKt/t2KBuS2rCyAZYNI9Y/Y89JL66GrsT/NHdARhjx32rqL1AR7od4WS 
 r7Acr35o9tdz5U973qmZ5YDikR433bkOSO1k2e1Wt0RzLbzksZ9se4u6FaybtBeNNHC/dkH2BlYHeI 
 TiUtUjkfTArMVv5+f2u72bxG1ivDs7NeGGOvAOM+k0J8wPRhbi89XID+Kx3u261jdNjJ5XEMRe56J8 
 C8vVVEC4/RENa3lbI+jjzHE7FwqbeeEdhdfhYsN9fP8eoqjhzXXK8md786QzU2kJfVH6UPuZ6/dNnr 
 t4fyrzXmb1OH2ozooATQ9w3WEttP8Q3xoqnRJaoMXbVKfgVXsdXDq2WK7x5F3ZAfVSP59GxwHq4Gg5 
 7O/hTRIiwRavA7bm8TUZKJTQ71VB+nF61oVT2gPoJuiihduCOrxZxze3jdBxPuG8trnXUREcvhM5bC 
 +i+cHY75wS2huVGkKuYjhOf2zzI4PPZjfcB2do5MOz6ok6t2U5jDq3KtUP3su08wZ7Xuu3iDb1cJMc 
 8Erf8C744x7x7vkSXJYYRiSFOY+DZVldneSS0nYop4ol20zqocVdZ+7hJlsdeSkAX5LzZB2yzqIKEd 
 C1rnI6cho2Og/PF9V3Zt3/WmJ6w9gnqXQB+OndDh+o0XGUeXYPkKW9TjtV8zD1UOHp3unkZqMX02c8 
 PILWQ/dunysWCLU2tA+iMX2Ajbi/G1eKytdvWBz0BxcdBxYo2iG7ckGAOQlgbMovswmbRejpCCK7jC 
 Ka1LopzGItxWRjR/gI0CygtzL4tKMRmIkkkP4253sX1zIpXtDGyRfc7uVk99Cj9fMUIcs/MQmFx56H 
 6AozJ51qeNqmwkHCpMW8hu1myBG15Cua3WmcJXV3uIaPUTNtMjkd1+22ODF3YV2/E1VmRVRlu106iz 
 /xulMwslundngn7tNmXp6NmObnvqrcsrT8qPZSZfhl3qDWhqhBXm5WTcszotDu2PpXzKyIvt9aY4rj 
 GSWrPMJyHKP2/Wq+4w9zMGrXu2mxEbD8KHqd53xkUNfqBqDR3rtGhvCi68iEn8GYefZIYLPoNINiZD 
 43pG90lj6zW6BRYjjqzepRO+W61tx0vRb9ZQtFiBt9ve7+PmV1c9QkDahSnSei95tdBcwhZ1uDau53 
 tyaQ38oh147zkjeyeqYR9jShBjUceKPQR1RsWyHsYdicCG6Dsw6HZ6Xc9fRI/ys7LLrcba81rI1zs6 
 seSlx9tQvMHcYUddeay4T+Vs7r7/lEqMvl7/nntBPRX1X706TenaGUPrLp1q9nr5cn1cqegs30IsWQ 
 yzxW2NR9tw5xxZ9fjcLdvv0mgbjMQ2l1Muh383PTGv8Z+meQ6+FMuc0Nlzxb+ijlG4S7TEfNzHz8PE 
 qIDU+tNPgOKJQ1fEs+T06x+GraaTeojV8t3OpAmJz8bGVnu2wO6vxjZ4KSxNw0eZhXzjX4HWY+Yzks 
 rYXLLxtqUiybDPHkVd3Nyxkmg/V0Mt5ohXrHW7aVmQq6NNyZxjwxhqBsDVqK3w9n0AIUiYDaXjo0kY 
 2nTd2/fdgk10SkVTQgcLxzIoNfYul1DT9q5o1zjdcOTduJ0O+qOWCUHzjXi1a/531brGh40FIaFzcK 
 dVbyMpl1h52gPvrDCkwtl5UYcfc08+TyXOanjp/22Npuk3cvv9+REDZgc0Ox7SMzkOc/X640XhHOef 
 NXMS46P598YvHfbJh21OUtZfH/qUa+tn+ONF4G4QK7Wada2zI661hBphkKfKSSS9eD9bkiCcUS/VW2 
 D+fNUz4WyKS6s2PsWk93tEJZbrKyNGlxyscfZrQjn51/63nTpMni1vjI7wWFgNLm7VoWpjsXTUw/L3 
 6vX7c+Z1o//sgOViLryuIY/V/bEbP6gptNc3waSvroRK3ScaOQau+mr3rAd+/BHjokdTj5xropOCLi 
 fUFV/iFX1U9wbg+unfNrz6g3twEtgxcj+LDpgQRa+EADMCrDeCk9Pqr3Xwd7eKIn6fHn+z/6r+JcX6 
 P/pvzqLk12kyXp8ep9+79K3RhgD1ttI4PkzprndrBww08lTzy5sgH1cZjv8EJ7HYO0TohYb7zLZo57 
 LXjt7wm651Ha+3HYat2h4ZNM+0pZHo/n4/uhynrRchU+4KYDLymEKAwKyeD7WwKzYAc4eiF55MdhCZ 
 yZwsFZr+uJ3tH8sa3kslxmkKnTjuCA31wJ8gMuJqi2BCfzrPdLFIUqPzcMGOA7upTBT8qlzC5bcM0P 
 QnRHzDe0DrO9pnBYgeD0O9gExisnBbO4TlTV8UAzjWDX8f3+NRczE0LH6ZnEbxeenRsWVyBcttfm6p 
 A9S3z2xDb1zxN74Xp3u8v3VNbihgRHzVxnN0Fs3b556kHb1V9Qodi6bekjfKf8XOFu7FfUv0Dh0UyA 
 1p6l0yEQlu+Q1hqbbzaqQr4usObcz+n93lK7BleyE/Suyvo/cLcBR3Udt1QIIvfbVdSpDx3x7UR9M5 
 +AxWqgirk7PwxCl+qYdI43MmDrr8ygbfoIB8DrNLxUgBYwua7GEQ4O1n5pca9XHplEIhxwL+81zUWs 
 jYuu9APySg2/rjrK4Zb6gXDqri4sFh2TqyN9t7x1CzpPl6WmvScM3NSL/Sna/JEY//eW0ufZK2dmns 
 fpnlYfeUjuN6dmVuhyXv/wnVmvI9fNa9ut5tF20/txy6XXFI1YZKYxraxhzbvPHB/DV7iOcTIJLM7+ 
 ndz1KG9NNZrU2nRtyNrYIjjWc78xplsJjRdjvTp2wTm/WOAr6pEu/4WJ+oQ43Wvk7O3vTmj72fiY8w 
 e0uswUgVBqVBEBWbJVy4o+2tNqH1/KyR5ACeA+ZaDlcz6yr6YDhI/vsy5G5rcNx0a1T8STIOk3MoDn 
 0lbdbP3A5C97pYX1bHKtpgzmb686fWAVMIh43N9N8/VmI0mfxZKpuZXHcHu4LsRGPB960ftDr0ZEoK 
 kA3kDsLDqfBJrXxlaH6dTBsKSzmx/21LtbYY53FLuO86KXQwH1O9+8V/FKT6ldfTG34qNbOo/dOXOh 
 R//iAN+GrqZk+y74WMTIaMfmXMQuSDfYf+XzqZ4+ZWxm8hsbiKor903j899q5v6sPwgPZD/SVIJ+He 
 NDrQUrfEW5bg9Ve5iwQxF5t9ih/RjOaOG9GSSKJc3Ntn1v8LnmO6doTNOqItDw3Hct/dToIebYdBXy 
 MDVjAAHpgparJq+0jNCJok/QcSG1fo/LpT4HZDmlCGIdSxvnCf1T+jLsbBlIeO0SVGzQ1K7guEJv79 
 7jrcBeCOgWEt04ZEn7A7yAdPu/W4z9Ie9M2RbGlXfh7/4q0HMqh7EdBUVpBBlFREBUUoXcLCIgoAjI 
 4628/ZFZ1VfXu3vs9z3nzg2KsWBErhnVHRF55pdX+2SIeu8Mp15wvqw9oUyZayZQgrXZmGVLwWWX34 
 NJlxA5ZSdwSS0JbNx0rWJ6ie+UEIUh6WZh1b8fiFLmoRLFK9udSiScQUZjlXhw2MrvkBHEmwd28XYN 
 b4N/xPcoMjU5JhUE9o6NiCDDZpXojjcxO7s1nGbJWw2xeAXPSpntwnMHEZAzJ6IUelXqVZAYOhVaOf 
 51s1F9mav5WGTb9FbSXRbZ0d3r47VqtpR4bxrlOxdNxi9tPF72YqjXcVvnAX+JXRC/PZqX4TmZyefp 
 RXxUcUSd6mqnf4xuYvUeyG9+xE1q9COd4PDlA7Oy2gtkNFGkdlkUG20FVzs7wQ7tk9BHKLCoMiOglC 
 c1dJPleVJ9b96rPc4fj6hBq2BHV6H2B7KyJcbmbXwjV+CzKL4gfVBg2mbPKpdFsTsBmQ7ucSpnglpo 
 E8Fy6oycZsws4HeZr9aFMS/rruF2/dAs15KSOa6PCiMlMSKd2y7PnvTA3SnoNKRj5DGZVSeAOVpO+x 
 S9Y8hq5taHtozvxC3TF7rV1e5HL0Fn6OPF0VVPTdriGuZqC66XqfNZ5wN3mIw/a5nqUodKpa8OiGhy 
 RsfK5Y9o/YiWpCM3jQkn0kerVE/ZhnagMESaZc3gsAvrJmFpJZauZhvYcP+3VMd3lGKbP17t7LJkbB 
 vr+pTdalDZFj7N+a3REGcrFLypAEf3zMn+pyNL+iKbFNUKtNjDbangOb3ZnlwWs1ZUZiBjizhKNdDm 
 92bRvwx7CGcP+KPc4zLEWeKnH942IlVo5deLZBPFI6nb/cneyzbq4HncxDiQBPg8aRCvVTdq4oy8zB 
 ocXye5wtlve2N6ruW36w5yY1IWiYFvic99alTJjwZusqUbq1hjtMxWye+HraSTalYBORVNqk8Fd04Z 
 l8f4azqpgMrodbpCvSuahmMJhsXYv8l7v+LSlx0Vu5Ayuj0qVHjhb+lGwKkeOmZo1OCRH1+q1dKt6G 
 h8UQoxvzAptUblJFmLntaRHn4Prujaf6sPM0WvlavALGEUtJLbvSCarzY9yKVUNiNorPBa/fVFptRF 
 ++6LSaNauMHRx9YB7A2A1m0DoCs2dB+9fVLoHqzc4NXRouI2HA2I98revkSHvxr1h8BKFAqxuu5Ffl 
 6fGwVxUR83ulDlm9/nqhDicraMoTMFdeeo4/GQzZvNDbFm2uk0sc6LEfBxtgihdg1oz1+vePTW7gEy 
 pYZd72zGH3rRzt8PPZ97Q27ndU8vMYmdxU6F3EIlBs3Qjc0wF5W4hXPR6x2yIFIa3IPZbKWMnXqbMa 
 2mgiy1c4ZhCPZCbqLsfaOvD40lomrde7W9Sbh9LmV6qoljN8hiNBZQYEAfwXhIY6L7pEUYI8dtT1Ue 
 VbOswA9pgsZVa6AVi/ap2KkHRgx2yYG3zld6qUKupjlWnCiCcgiVtMjtr0nrDBl5+CmLtVaEzxA4xJ 
 GZqxa12xDp+EHsB2BX0PbwcaXfVuVdlxoSj8m7IFRLMW8iy0sH6RA3HGeU52ncMlNJusw74iFVIrF6 
 GK7NSc/rAenUYj0xvh5KKll7fA5SeT7iSP78UOOvxfA3bBHYE9k2kl+We5/5xtSifaC0nXXAZzIjGh 
 fWIrFyoJ2hSbAJwQSKXiGYdu9B62Cv1WtfSZiYsEoHXguT1z+tt7ybw0v7u5S2eVesVUuIkpJYr+7d 
 yHi9iLtBbvYA7otiptoLEGgSt9xcP4NO33pV4pNT5KjbupbGeIuWxzSn5B7HqZgpyahJvHpvWpeRfd 
 u2kWSXo4XFYXLgx1iJbqj9EQb7tSaayLbHJZVot8X67KjLdBbPcnhWtb7Q4oXMvli4Bkt5D0yGrHlH 
 lKXplTqeWm4rr+i9Rg6TNJTjyJltlC0KWv+cdlMRv7qFvc9k93Fl2AOoO1ldRNkUfbmeDRp4x/ihz2 
 HGEaa84TaSaznaaN9nJdghyLWaEzbYo20dWJgRRywJxbz7GN2Mmm8dhoVzbpOsV0zn4VTZaNCZ5YyF 
 tR/YrN8hls9PhC+01yGKQF3JJMfRhLPVqEXlyzmtVuy0CtXO/M8JW/eweXG1by3b/UM6yT/SGqVqYx 
 a/rQppge1u4tdo5GwVOYfMjbeEIW/CiQqXDOUHA5gfoqSKOB52QnXYLbLlKqqA7YFJpQ0+BQeDvX+o 
 9L9E4YLSMOM3uTzxlE5V0a1Ks9OgsCAPjF/ocJQZyD+KVrQXrwyXqUXcm06N2nFN5YTmW0W1pzPrHB 
 MhapT2CX+hDEHZebOhTuxjYNodkmc7a+QJEjxvDx2JSfPQH9S3TE4om2OHNw6zRhCi3W43r5kNyy8Y 
 YTNoMsVmzh2iRXE9PViPUoM4qW82PfHSASMR8ERzKRTVXovqIah52UXUuzVx7nt9csDqI1MMlyOYf9 
 abeI6GCaaH1hsWVL0kkGHFydibREPALIuV2Rmhp2hmvVZ8ftO5eXNL6pHgnjfH1pgYcsgZsm9hR3Rp 
 Sx/rS6lDNX4djWCTGEMUdRZj1PQ419yaKTeL1aJsk5eGMjtElrybDxznl7KacEg02ADNrby6FCBoS1 
 1etEiMzsTFRkVxq4Zb33OpZ2euP6wVrHOqMHip6xownWN7FBAQ5YvV+OvFZs8eeLKJ3DlHeXEfM6F5 
 4KZeT1wCn19Vp5pvQcmKAO7Gi8JdnsdvC7lHVjnjMrSP89Nied4WWA+69fbZGa5SKX69tvnRaqi1hT 
 N87K9jgU/lhSp0eA669SSFJJ4/KJ8RLL/oXua6oL4OZVYzdYHDu7FaqDPca1JSR6VyWbZ0mxWY4h4J 
 W16hzWKo4SK1BctBrPprpS/fMzuAssHfq+eVNqGyvzrzYMaZoqlSJjlp5EErzMYFl7r1uhsWmN1UDz 
 8V8gSimIGyj2uOYHfXm4hqmB+Q+g/aQ3XS0IjqdNcn6JQ1tOnAkmFCGmYrz9irF3MQq+VTETQFf36z 
 2oTxre/l2I8ihNv50KHftCt3DjZcKLWZXT8snDODWT5/GcXroK7uRPdRnOO09Do/5dVucdyIYacB8F 
 p5E1754m54nsiqozdPTuu4LuHprLFYvdPZwwPw91e/yrSO+3r4yxdIxiiXq6Iu5uD65t/kaz60gL7e 
 gCWsicYZYzvVqAbCs8LR8TxU1h1orPZ3rFaIVE2/m6GqEmftFRcWSFMsrGk9c1HLTPT1odtdfHtrmp 
 TsCwNtVaAQWIrsuKu6Hm2HVMIKXV8ZJNhctcif12r73ls3S7DUSjU5vBCtuQQgbZ7+AxnuJb4s+Zm2 
 OypKmueM1c11sm9XM5iocFGqbPRdwi46r5mi+Waa01YigChBuKAujjcK99nDWr7f99VacdVbgfTfT1 
 lV7sVh3paEKnDqGkoeOTZrarm6h+OjUG+prPcJZDj8HdoeRBBXpXoYsMNaxLptMzM/M7mQIPNzeUVB 
 JBMh+10ejtgEu1fBQ6L9e2X5rtaDFrDWtDevDXi6IJ8UStbKxHHVl7lOvpZ/yF7jxZBlvUepk9Ste6 
 +MhVp1ny1TezQbdVenqGZ1TmMrtDwhefkkj7xGUo6PTkgHw4EZIRru2HpsIPCPT7H598JatzdBmzWz 
 nFC2m93zrPM5fND8ZQNPEMbnBhfHWpTgVORPrajMLcrmWOkSz3lyYDBrngl6irdZgm32wfZcb6D1PH 
 th79ljLc8aoIMsVqVTgh/ZpLrK5udOV106+O7DuYlFZL7ZOILP30AisHD+XlWG9OS0MfHJUsE6TC35 
 uMv1qbxE93R4mV3qvEhI30ceAqNGH5T3mtyBXwg9EfQ4/ptBzK4j5aYPeKKwyp/auruRk9FLkmu2+U 
 i546xfb7+oi6I2zyIV/6bLxglBibN+dTMrxn5B3ArCcVD4HRfuya8LtF67gYF55TTeM3oOXcN6/Bd3 
 zGsgdUO05lR8+uYxsbC8PusItuGXWtWU5cXFhPZOL0wy0hTGzVazCmD9IIrogckMaq1vnne5sjIv6w 
 kqPkLIaG0HFt7tmMdiieUuhsRL6SsO6KTtcCiU3MhVER0tJE4euJuPFl9KTlfo1W9G2TnFq9RoKtoH 
 qNa9hBmemXS6uojzu1HEsu7WYTHdeMeg5wpzBW0qLoy1/n/rnbnEzKDkWtrDuxsObXpgpItE655wEc 
 AmfnvSwQoZaMctdaiCwqBTV1K3sRdmZg3TBgzRsUSOw80yCCswv20NlN4eDqdnJQi+NaNbDA1PSh0y 
 2mQE63fm8MV9VqhjZByHbU4HqQTjRLUOrpKHUS9Wx0WgP9bL1LNzv1dlu+fC47bIDzTw3xCpuNO/ZB 
 1RFwbjSPfdWqXAGWJ2Y3mWal0r/bl08pta8UeajF75ULHip8TWlk5nJvZid7SrasZMgipQXKsy+NGk 
 feHYFw6kdtLReykmWwerczafOm3aUajOhmd2sT81LZ9OeWOJKtk5PLgBW7VAQ1EznvAfCfTGFldsWc 
 BAGvSm43I+81qLp0Rls1ySP0ry1PsjmI+sX75NHaNS997+e8mSPM0+l0sCV6apJL+n89W49oYB6NU9 
 dr+pfF9NBjmakGt2ZLZZcoRO1yts1Tt531ZEYa3uADbtP2jQtlVzcxEuhLjvH/fEOOg8KbPF4UBD2S 
 3NdqJmvGxNKxfq5JmLHumKwydh9f4xrS3OGqNR9KnJJR+O0Oyrp0LkHPBTctcodk+buucxRlWLxYGu 
 3eqCu4G0g844qt6t9M7VUy5nGdmj505Z7ndRuo0cg71J5ALsdHOGQJqEZoqRdmd+3++wQIJq76a2Yz 
 BdQdV3IgvOOuh9Oz7fpLOw9D3cFO20eDLCW70EiOyB3JWHlPSnEz0b03SDGLX2R6tBZtTqbwtos1R+ 
 3HH5UX0GrJxE0y3cRKzO1QFwGKOdp8mZl9Ispx90Vs81bdydw00Mhj6yLzAUm4AziVFVTmISD2zYCA 
 bquLmvnKjWYTSUW1WptMtp4aiVUkQeMzHK5+IgPFsuYpf1nHaaK8k59DbSkIljOkNBrQePmuApYq4f 
 IZLHdyYgcgk+1OW0dz7c0XEE6hU4rhGvC028aAnd+GPFy6Jb2TmlLKo+kt3pKHWMmupf+S+LmrX6tm 
 7uTvpY+Ak+T2yLdB9BhGi837pvHW6NQuPL58pas32aNB70v1Ovt0nMoi/qg193jB+Gl8wWtdlaBjGV 
 Z5bA3vOo7ULc6NbNSHgZA9+Z2KmG3WVzXx5Kc3vQW5ya+m8hHe5+G91TYUU7kjvXuaoWd+IMc0Zzjj 
 vFkNLlxqeyq7VnN2ogCu49d4Xk7npqrXmkGbkQOKM/k0Y0fHI2ioxF3NSqWaml2ctwMoVwvRb589gJ 
 RqHpY8kZdy2Tr7VsztbsXkSrHJSjWdB5yrhqcUlehVCXBwaksv8ZbeY5JaQk3ymGM7cTeWhg+o8oIt 
 uaVaLk7BSsYOF9UWAw2wWiF6AFam65Eo8syTeZCUsMRfwhooLNoVEnlROyaw1iLuCNV3l/Fmt0HCwG 
 uruejjVbFydkJoCXIeBbJ1dqd5rZ3oDpcprdM3AMcljSTIrWVSa86km7DeeGKzpfnK8OVuoc9XoVto 
 DKh6RmYx8/P6n5ptbtx9sgOx1jmeN3bTer8GDqL9vCYbfdq+ei25Zgw0xh2hEZR1YZrUSpeUcLbDl8 
 leJPM/MdaEQf89vPUaTUE+3rOF+vWsxpMPUx/pKhDhZtK3PjScTv3s9BeCnE1T56ks2wt/VKe9qo1A 
 x0t7SUrQe1IKgyv/bnRrLV8d86CYLPGleq8MQ9Xddf3GXYEbVKSEaQmhXz2FZ3vwolVN9dIrZrTQcc 
 aceS2tWlDmxN1GbUUQ+ncuWLsDJ2okdlFi3a2eqzUb2R1GNb90mKdBYi1EvIx2WbjQri7541yXV6zY 
 TFOpbJmnYosKdzVb+35XliLm0fznI3MWavTT1JJu678LHTGCnkWiTrVQjyhX8goM0AH+JBabmlXyhZ 
 KuKrXIcahXkWcwdsoha7vl6Azpqd7d7beLs6SUgG2vj5Bc/rW0YpPmFmmCswtAWKjYs1W/n1nr1ALV 
 22yVOlij6DBKMWpPyGBjL2Tml2XZrcy0mv65Qm+3K/UAzh8IZnujS4zRX+uNTB12UfA8XmMnqeb7Hb 
 vWifPZCu5DtTEou1oIZyIS/extIg7c7p6xzFIEC65nky2npQM0KtMv0OTmr3LlGIdVF+H7qwlHKdRJ 
 W9TF2xwGnUu892knAIEV9xt21tsPw+I0jZza5S2T6U8Jk1G1zojhS+Xy83bcVfBOOE5VYLLc4CGbND 
 cDbcWlalj43GuSdys3tWFen5jci9zEsC5fsS9pK2LjoDDQo5rA/2SRr32XiGuZuuknzrnZW5o3Le6U 
 ciWB9BF3riy1fCTRFdLTlSubJ73Idg/SIfho58mNk9e0SkjXTIimYqBTLjqjhs9yswbY008x1mxTaX 
 t7Bw/9TAlBHwjN5kVEYEQKqtx07mtbHqYzkCjXebQQ/FXkt/OPIzr+8AT02TT6NGspDW0nXyziNvUM 
 sL5zqjtJr08xnBtdrfDiNYJgKX2KJPDF6MBR3uV5v6iMJ38LLCrzdRRa1hEG+KW3ec2vxogCDsbpBv 
 qqesA2871VtUrVWRZvCI3tcS0ZtPlsFFmouVmdQ2witsw6w/boy8DJ9PhO1p13GPHIM0szw6q364HY 
 hXZ2rpZ4inR6Q9mgnVTxxX0Wj7EqrxG0kzd6T0I/3RBJVbqz4Vrd6TieePARM/FoOgSTaOJ7LvAfgB 
 SspHLitHVbZRYVig+ItOJ+df0IOul4oh4XQd0PuSvHU/ctHJ6pZCawrfqqNCCT9ngfG0uk+L2KKo8r 
 GwpgZj4gVQArEqINGvl8b67GI4Ry1Hos7CBt5vtLpq1QLpADWVlpQiaUuiPMpFTHkHjp04inNWfVnZ 
 1FRD626g93qpKnwtTpNQvsZkUuNj3to8+JbpnjgAWRNkpcbwXEqV0drUzpnLk0lu6crjDizznzZvtb 
 enSnVPjg1FacjAqOWL1+MQjlNfZCZ7M17cFmp3DxfVrsQRWEBOPwM1s7seV9NS9OUNInKPFY6o7rnL 
 P7oHDZrnuSY2s8/LAHMdN0c1Xn0rIgY9Jo1we9kYtWSqqQobecbMuXqxptthIdaZaX3gwhmhlFtwts 
 tKB+QhT1I4uDb0sKg1KxHRosC623yGAMt7xlfWaNNyccua41wDTL8XLLUvvmqPeIgyc6so8KjPeQfz 
 0ulB0c2vRzNTT9BxNrvqwet8jqyW4CGtap19bXk1jsWz5yG5GwI0UOI4NAN3MCG8xmg8m6aFXfHjdZ 
 jtA6vtbqZGRGiSHx8VXz2/nizoFF4FgcExwKx2njH0cX9a5eVQY6tV2SQqgDZJpk3oOkShe6fgi1Qx 
 DrWWsZaiykcSjZY9rh6lXRYYzjtCeowM6vbsgVrzfT34LwXKik4r3SUN+j5yT2aXUlpjH6i0nV2hBo 
 32qQ6htitSn7frJ6Tbf/9BWblVamzLSQlehzmxtop+VuxIKosL58f4lNsChSGBEJwdfJlalid65DW1 
 ewesxc7lm++OBU9KJU78Sz0aZ0lSzV9OspDXV2kZQcIEwhHHCXsKyUF08V8DFegw1ZuQs2EkhBaQe0 
 Kab5jqr9vySyw7hzKX1Cutz5hUS0+7pqZzb+0cOXHey4+PELxdbrddUJDMbLAVLxLAl11f8oHivW1h 
 nVC1Gs+r6OelzbIgjBe4u6z0lXXhNqT45SVdarto69TQmc68RAdGc7rn2uPbMt3gZ2vH+kESL8epO5 
 CLzRNiHqLI4MlhuxircqoABkYvp81r1GF3FQ4MKuvChl101LoHG90q5nDQfBrQAdNoZbEyAwKDwEPT 
 iqbNDUHopXnbJCD5vqo9KeJyPsnp0xC/wwUwRfG0TmTQ45J2d+8xyTmc0ygehmE7Kq4YsFm0E3DzT9 
 vympqKWPxpnMlm/1h3Ks+C+KLTLcfO4TvX7/RK/Ya0VPdUaHslyuSXM3hrQirLAlS/kGR8qk2gpmwN 
 GeNzrtDJXpFlMQU27dkgmNXy4uY6XSEhc9EreuiwJDgI08RAv5q1aBJTpy8sbtbY5qjMs90+SJu8gL 
 FcynAfkFB8CF+uZGX02jyrT6gHeyVJGsN8PU1WpicDDeyXXGmXJZ6Fokb14Wp+QS9ibrWna2GOPjdR 
 at8/Yxp8JAvckFuUMdzrzu27LnoMMQ1J9ZaA+tn6R1Nu901RKpiKeW89WTucIymJGH6BFXZSeTaIc7 
 ZTgCZ1Hk554QSoBSrJ1f8EHuVtbnZwb9SaQ28Uly1XklJA0v6nGxOkHYCMnlLO8n17Mc8sRJPbrtrY 
 M16c0rLjbLbwRmNvwIjEnN2lPZSsjHjVuCyKNtBaXc0eyd7xb8N1yqcZBaIrzFGCM3P19O9KbjL81u 
 c0SLWD+CpiP02kkEwgFZf7q1/122mm3yP5UCZekYIEvPsVpo9XB6vmmredqS1HutNWbexdRnj2SVK0 
 uGCnUmGbO9e6xY5jQtlzfEm3SKRSOhwLM8w/TlChEDXWx18eiOY53mDYHT7rF/KV24LpGisaG8XOXl 
 FZwPV0ddiwUng7oEmB2JWnUYapCy236cFnpRDvRPyp886wP7MwxX2LGvelhq9d4UngMh7khW4mg8cw 
 47uGmbVX2ozY2PHlzZtq+ZA4WrU1EC3FYYqQs7nUKELXDrNPL06PRWO8WAVN/XgoMn/Ypa1tuTqnl8 
 7jm60Nz4lLk3FzxVQJmlQ0GC47Yo+yzvYvW9/oiA3N77RJUnGwKw5/j3KFREwILlPPobhhU68KE9Zp 
 Xf4J3zotHr5nNlnOtVbqcaXeMiy/vyA47JXILIL0ZTwnLbi+140FJwWPE7GbV57D43v8+SpBRqQyF6 
 Wy97/Uotd3brQrhVC2HqRIeICv/hVAbEDJDZ5ltsR04lw5L2uFVaMhLRcyU/DkRp+Di/ubN5r30Luq 
 sbXFGw09hQNWc1Eaa5ynrYgpBVm9ta+uM542X48akqk9VsrXZdSvdzT5VHGplpjwOHq8wu7bB9ELAL 
 NgF2vNVc6MWCKc1vcB2Ki7tp4I/rVbnujvmZ+1lW7cGt+4ecDiRWBSbTq0lXdCh0G7g+Q0/GXsDyOl 
 ewaW5ynkt2KYM5KR7u+NhLcKTEpxNH/KVyrlenlZfzRRAPXyQmiZ9QWrsL09Ja8mWV53W5O41NWldr 
 KjFtNAY2yAIHV6HoVwe03T7AmcKNfnsTrJjsHduh69mM+OWL014saNX9VmdR6YxWiVrJyqLwErVrmF 
 5QaXpcWxB3HNw3mgUVLC8a38hH/Ibh58++5nH5pJaWKkndz1vn2upHwy6h4bdpAenBmS8jrpURuaA4 
 tarUo7rBA3lKrSWeUO6t8jQEG5R5ng5ZdPNPI+RZ3y7wmwFbOeCLNyT60T6cCctV2UI22lG00e/dKb 
 kWqHoOds0pUt5jyk2pseXehFlBwvDCJzcznFV7EyYaa5it4ZcLyNP0fUFm/LpGnu5ME2TYe0mox2V/ 
 oCCDtl178LBu0y/Vp6kaeWGe9d9YUtbKroWnza4gaLBmiFdo7gSA3OLh34wTxfi9upxy0PLtriAES5 
 lAn1usRxQZ4WvHqHLFRk+SsogaFeN1s4AQXCjTJ9RvTbnZpexvk5drPlwAodAqMyefXZAbm0+aWd6w 
 7bbr1BDNU3eJmYxGKut5qJbpzlgZdnosGJ6t64mT1O0J4rbZS13w1C3WUJ2zMtITUgpZpW9kHtBEzO 
 uU+PsNuvyxqHeadGNfMw42rCm1FMW04NVssKW2w0hy2UeWNZAfIVOZyZpGed0tCCU4ueD2znl8Jwty 
 ZlZ83UPX2CTdSOqtrxYyi51GtpizmrPHwdhonfuOM4IpEBS297ez59ixo8awlJ36tayPEDvlx6Ijye 
 t+DQ7lzozgWc3cX/yjBurcrsfVkZuDEy89W3SbS3nfINjxjOvQ47HDcnDW0xu3DX3+oB0/cOMvWYX+ 
 BlRyHmht20jNAEuOMMY5rwclE7r9WCe7eETHnT0AhHWUyvnAa5p7OA0fcBzVt09ylVvIXnCzJvBqMG 
 SLtTYJz4OhIa/HPez4G1tZZHXdrSijbz0sr2eZWSnhVU1HXmCdXJlJT2ep2Y7cWqqV3LTuanYE9ZAP 
 HW5Ps8lab7clWjjVJ7VaisIPKaSZBv0OyfxQQ17/d7RDbcGdJvE1yynY8EaHKyGfhnJtHBHjWYVkUa 
 KzfQx3C8Ey+nngnkpe/d6lKMGl+5oXjKs8oQ6x8F691Srr1BEUH65aIKdSiM96TBH7kZamAhka9ruN 
 h5v+gpeS3VxuTTEdiI+kry0+lQHPXY27fCYUONSrV20xAgtYIkHT17vpvYqWcdzppHu3VtWt6ct5MS 
 tz2yKKlGLUxvTaKsopjV23qsb82vjDnqtc5jFNvPpSFmORaJswnNhMkf3wwivr+sX1MYfsEd27276l 
 B3lThxNAHYrtnqky9gVhqMIB3zwXs4WOzdplMoVgPAxPByq5UWlODLPRON1FOvykDdLelTILCd0+Kg 
 xKAn0RULrxCvoEuQjpb2VF7c0pd46y/rtqvY7zDYvDS+HYO1t26XSbsnUNqSSx0jo1tpZ0pTqoeJqt 
 zab3Lhev95mjy2J+GLmUjMXaaQUGvyaMYePuGXtxHFyJcaNwflOPuDnslfud5Or7c5HcGH7nPubcrN 
 ev3R6+2SgfI1mhcveONqWRlS8RV/MNJZKmgCnRqwcW3uw7zcL1TEc7A0CF0/QpThFpiVS2M9tbxshp 
 dGun3OI+h6aYnjH6gcJkPRSRUdf76JgcZCGr+KRSV+n0FpnxWlvcOBPz1lHXcS7dQZnDHNrNzppL1c 
 4gzKPMTORT/UGx0E5qW4VG+qfZ5fUZPhM0UIXtX3AT+PmCIRLKZl7Pe4pvDrCc7Vsef4airabzY6t9 
 dntgd6mKeF0jN0NBCHzdEZNV7YnhVkvpV4hfACLcDBokYDG4tGwI0wGVXBupqAXOWyBXXkbF9UYaT5 
 vl0r2/GhDcuaKAo+DuFR7bGuzhBsZoVuy70r+csVYbrCtpfiXgj89V9+vWLXLe1lxGDakTDKftCX5k 
 L6nNI3X9cqt5u3Ee1w4oJkLepyt1udAZpvKTYjbkLNZT9vINU8sc2xMb5AqO/IzA3VLpMlZblBpElA 
 8eVx0mc5woxwxbYxP8nlHS+yGWbnt9p26ttNMJ1gtWGPC5NLTezo/LRAZ30CINn6bR5ZZrS61RvEum 
 /vn9ZBVhSZag4/nfFsoTuFTlJ/V2M6iv8GhwtV1neOuJRRKeB2oXWqX7E06THv0dViTjgw7Y4hcPGd 
 3RbS9axuY4Bee4z3ZGnvbVu6GdiEXE2fGIKmT/XY5O6pmt3LlNUhpNXkhOPUttBuCPCHeyCUiNgZM+ 
 GLw7KNYCju0T5XJXEGc7i96o8i0F76trkpCkbQ2aBfvM91l+1gk2+CR8ofQQZKU9LYnozcmX6vOFsn 
 gIjy3Fy41dC6QyyJjtVzb3gP/FerLE3yNSws73mLWYmfNLtCN2IlaFzVv0mM36e4hXH9KYW7SVfN0y 
 9w9l6NiOVdTUpOmts2kGuVO0/URkkszRPH9X588iGtmkM0VGBIpWBTcnVaTTnTaBHh4QezXeRY6wX0 
 xx+hKDt1WhSAj09uJFzUqeXGWz1crT8JQXrtjgVksnLM3d/EbUkoamcLycl/TdS6P8fo04qKoxPL0m 
 qzs4E2cFaDF9g5K+EPTLxlMz5mr1uDRmEQDYbc8yLnYT9oGjN40S+nu9aQpp/xhaSAdMCXVl3dfq6/ 
 dtZGGq6Mr4ta9Ug5f7yZPYlo7LtuZadye6G5y51eQpk43skBIJ96qhIwCLVNCNfNa7CKk81SXT3CMF 
 nvlwQJ1xGPzPLmtYDSSTzgq+9fKwTwMl9BwzFyGix5Gbsc9tsJIRK4+PomXoAGxOBNkpsRT3pemNWp 
 yQ0Zj/1ndEWf/cJzwqNjkyP2tus6m6lUERT1KS1dq692IzRwb4yDTKIujzRjolZ7PGm07vjMoTKn45 
 Gfi7qH51EfCRBboSRlbzDq7S5CrwiV6C7JZGDkUrkTeaDUKpe1DAvQbRYHA8YxmByy12mMZawaL1UG 
 5P5SiyCo9+ktTR5RqCManqhQGXH4oelKV2xxxxd51Ra7Fvp6DEQENilSVUaHR9hHsjJFqoSx9YK5Fh 
 29rHGr1b3J9ymlulOsf5THRZPbXU40Eb+ijHu/rx1arlGkVigdphmy2a07Ctf04H523+VbYV4D+ps3 
 v5k25MF5VUtXraMf5kq7UcdkLWkfyMYAPfYd1oPO4rUtAvG9HTN9seFHuYcI0lAnWbLWzboMIMy6m/ 
 SfkXKGov4MPHoKz7Yyrr3ILaYN1X/7pRFfRcQ5ZFe1bRW1Sa6FTOhXTw+09P+N94unNz8xtXB7MUuV 
 okJ/OVrmbyY6GG5mtL0p1MjWiKKVQfmy0PgG10kXvDt877bQ72zjroZ1D5EyJolz28lC98TPXqRSky 
 rZJoSlbJZaP7gkJwl2XNnC/mS+5PDZeBj79mk+56OzHmpFTDSRYLNoxKYF1eNSwBPfQ0JDCze3GDAx 
 twtJlMVDyzmge3HZkpt3YxetWTzpc+fRI0/Uyc4mzbhcfiTKQtaM5yKVXpdRpEA9LpiP1B2xOt/P98 
 LUgaCdDFRCIq7dUs2VvAqMkwuKcxC5mX2uL57JTStewp3nsMOGNXtRqhxQ8j9YoeregNrFT8y83dio 
 7vbHs7VnCcSlu3tbW98q4h2FDKH1JI88gA9Whycydp5rIULadHF7NSNPeLnPJuRukTlPcs4JiD7xfi 
 pdd9+EI4MIeNtD5K4+00UUyglqqfu3gZf7pZYYp6bFtyvG5BIySod9Us5HAq/nj5jUCfTTIVFK+VKo 
 Z6ZwNtWAZIV/CC3M7jeuTm6FH4J7fbkT/ZBctZOLxfA+oj3yR3/psGawJ83bUQdqnW671uG7IkL8sw 
 wQRKPc8ifBUGIiljg5jVFo34txNPqe8YnkyW1XCVt5Jaf5STD1AutzZ89wj6/YBNMrUqvHq0KBTQrE 
 CFtTuMZdbvYaAsphS5kWVy7l0qTM98a0MhFvFYAiis16L0Kl1Rqk/Rs8VgVBVtrG5DjZD4NW6NrFV0 
 N3P7IrnH3216xazGaJUkdgseef3Eqr3YF1J2d18erUQqn1VYaznxIZ9CajNb/y0Co1UfT3vGGS6+Yh 
 G2d2DP7yOc6K9Nqh4tbtZatBY5hI4f+7h8WB3MLtYRoUB4DyFzsgU4dI2KKY6tXgkCue+QozN2txeL 
 ddcsICs2gSXth0wlsOCrsdWvBerFdIvmB0A1rUG3WzW9Ed0PAXZ5FJR5M0n+DUZkFFZmC/j6YC5HRV 
 NqqiTrH3CkdhrX3nyEN+4l4hmts/wYlOoBSyCV6N7ujYbTRpd1S1JvqA985yd0Z37E8GIws2GZWBF1 
 u5XOYV208UWwg5qK9s4582BWQQP3lhe0X79NjStzlNKs932pglYVraZW8d3ewJn9XnrgcnCKhfD1hO 
 7u3o3vVoRk7GJ1irqTsulnFa6e8I3tzlfw7JS25Uue9hRJlNVdGLrwV6Tdjm++o18Grd9m0YG3PRyn 
 p8Q0Z/w0lOJGuixvM4lDnFkwlqtkkkVghxZulETjNxDLrNhxqlXbQHkt2Ewnq0h2yCh56NPOksmLAG 
 n6+5U2BweAtCmsFOFWFVklszEOb49ZxZXA9NvOUwdAK2quLgfhNfoNuz22XWTGFB5Qcw479/xc8qMQ 
 ebUqB+EBu+R6V3uGE1bPYqAxk2kORUqUWVnksC40J6fpfsxO6o3GjvZau8rQFjiSjXyRVXK9y3eBzb 
 yotMKb0d1RqeAbiG63mu3TdzabeYDF1np6mWW8eIlVl6fF7fnotiyQAGYp+qRMayiN9Vb1Ipi/Rqos 
 xSe3y5fod3Ih4OxjFmMlxus5GHQ7R4fRsc0DbTlpR/NKgq8quo1vZhZzSzgLmvMcH1sH1xiovtoyTK 
 dTYnvz9atWu3Cak7n0i6HKJGxAXxQLZJ1rsutkUXoONXNTjq9HuBdl/y2UTS7xW3Hnx0qcxZx57nOW 
 n8uT6e7H02WzdGkNeqdN/L6JagC3OHY7ZQst5jibBAugNxiVOO9W1hLWSUVkl3GbY8tutE/1Utt4Xx 
 fv+hhAeGkKuxFMUP02NwQV8BUusQP767ToHuz/EzEi21yLU21Hfzidyb8HO7iI0G3DxhYb2Vxblqae 
 fyqRMC10aRRHasxOpcktTjmr6kCjohs9eFbJj/M9nKDJpPHWa+4XuY6MycyG01ICNmBF2Ml1Z4R8ym 
 GAUzmCAad5qZUOpMVoZ45OwujmrmegTKyLBafo2yxfGGJtdZpJJF5jBA/D91gst084ifhiFaXo9Wpj 
 Hdh/ZLln1x52kF6SPWExHHKPBCBsEKX/AxJT8ym3NSuXHihCSwkfS+Z7DwIjM+6z+6lfp9ppSyrVSX 
 J674xH3d66/nz1izzA5u/3prXxmlH27V9aSTfen4vCNel6fyaDEZd2Yo8ljOYYSonFfFyf+Dn7Fwf1 
 lbF4njXLunF4vaAH+HVYr3B5y3SWVjF5dkZmdz+1AVPSKva3kcDxNqawqWm7lhW3gmxm8rsbIeIdrm 
 UNL/hR2jDIvMd004v0s2Ruc570xBxB+mUb+kNt6fpexG4FO05tbEJvjorqASfxBri0MxgaD2gxQ07j 
 LOQydcTmChXVkRvdTwOHmMJsDZZvwbRDLKWgPKkPTjJFFBZ3Ix2WO/hW6hvlEUjlkl96QXdlrRITa4 
 A5x+8Ss4Y1DSR4Xd3dLCvs4PlYZ+Sw7vlj3rbWwJz+c26KvInsVSuKcSSvI3jUfaC4H6uG5Hj2tXhm 
 J50jmDg2tOm/TiZkl3d7h84rPksw0Z/OUs11NJ5NW6rvJKT76VFjevJneKm0O+keBLm3epL4OQ5kt2 
 yftGY69ltm57cA7zXmlzKz0vBSptbyhaO6fwMQOg2HCwioym4u/4IgpeZGVMAR+kF2NLxqn0jY41eh 
 Seifc2NM/VLWpIWuUdOPnCNYoTMraJWS2MDrr7GBenJLdnzCZfGbbq8vk87HlnogtccOFfl+RWZBkB 
 Ki438q0FTRWnUHVClEdpNSX2wynQWxbLNpK7l0qHR2sDAqTDxjHF+eeoezfuq3xIqhzBoWNAm1cnFl 
 c4c5VzBEaj0hHtMuXQ4b9ntZqqaRiwpjFnxOuXN9G4SzZ/L4aGxmeGv7m4DHfRq6YrY3djk7S2QTiZ 
 80YEPQrtsN4Lu9AHoSttuU+taHodCw2dmmZDsbgZRcT22l8sz/cBmwD5/QxfrfMXsdFWidBHdU0Ue1 
 QqDReM8utI6XF1ubLP4cOMN4E/RZLxTK+imfymR95Weu4Wbhqrl8qscLV4bE2C8Xd+28WsCt27afK9 
 hJ04a0csG2S1OOROcRL0c7nao41K4ctOB0ZqkealfnE/Lskzbe/jaem1Q3espah1cQq9Sr1ZtHyRh2 
 d2vIuh2xrvYuNDJh+x85S2cCtOthyVCfhwXwkFp6OwKGnddJyMie1WCONde4xuJuEvMWErtW4++ge0 
 Lh4lxvOWfq+HIP2b4LBLwar3aPBRYfX2BlDxNDrptoyPe6w8kuXj1zAodwN4+yYPegH6AO8vsbU6NV 
 LWuQu6Qhtvl1mm9G585EkHdEyZpuSXH6nvFg0XVhvBIrxi3/m0i4wOAuM63kT7q7ceZhg1IenddjUY 
 tCwWrqRORbZRqzTDN4FEEHAha6BmUPhsnc8ahnlNvq93R7nGvmTucoqWR4e3PC7Jej/3rqLPQbtRYS 
 MeovN7f+mOcLV8xNE5mf2l9gfnDGlkecvfYR4pB47S3Jnfn7i7gFKodtL1mZppianFHhySHMylwfFd 
 PO21DeG7FzVC90Ggslu04T3X2xZq49PAsvwrmq50lMu2bK8wSSORnZXnTFi0h6iFSS+uXhd4w2phOP 
 9jQVD3ekvesbbVvQg+k2JGIMAzHkP3x3N26GIkLQkohwWIvc53IHnpqM7dFZfEyQ83J5Wnz2z/PE4F 
 7b3eG03R94WA0BOjXa3c5fJUu/vESV/qpbiPSwl5slO/xfgf4yw1YN6rFxdTurfGyfZ8aRwxuckwOa 
 6bDNmBvLo/sNgbY66N385TmHQxu2Cx2PJWh5gI8XR14rJHRJtZSqm5XHaMhpLhQrRzUQqVlcZLympa 
 e+RwWAjVmnLchYvK6QyFMCY8bs+WcJcQ6j1z6ghUHfa6Nkze2MrmVqhac8QeD1KbBLCxAz5cYbJI+u 
 7u2VorSIxEqdu4OlSTp/aIVycnic6FQ+EWZcXOB4pF75TclaV8ZDu/+/nmthebnP56/bLzgTQls44v 
 ia5G+fbPdtx9MHyQz/PzHr3ZkHsJ84bdf3pIfJdJ8E3HsMMp/k/175Y/Cx9KHuOiLon0I+tj/21f+3 
 5XoD0TRvgr4tst2EwmJ8kKy8s7zi2E639X/ovCUINDjfnLyz1vNNRTNsS33829vQhCbX94+n5PGSQl 
 MX7ODH8TQdBzFMTXjB2kdG5YZKVasBe/UnuaE7+TA8w5/I+qOdvCVdyHhT1QjkaeEkafvfyJGZnCwX 
 S3RZh9j29Ai23N/Wt4EnhspQfyd9vwlMW+TONuLk615bx2awelj15cwMv3kRYvMbx62N2/vNBSp1mp 
 vielvrhe9fTD8mpiS/2xoV+jzN973n3Dr+SGivK99vPws/HPknd3PX+7PwpfPseskRiRu+9jw+cvvf 
 xTekoj9/scPSe9Kfv/8ccjPfyD3/GcCH1Ez6XNikoTPxgovcDMq0f0GfnlLFmfzMTlQ+Akn/J2j9s7 
 Rw2csNeMVFp+NqH9gqr8z0SSlkDMKZxV+wE3+zgS9M00oQSHxHvUfZExoWcb/w/7GOwPPcpwwoKn/w 
 NN85/mJlDB8Mz1ZhP9h8SfT/5nj30xPmKp/Z/o30/9Z0nfT32VU/mH9h+1/euuvDH+1/V3KPxzlr/6 
 oAs+PZIti3zHzHwnz+2/AH4UvlcK/Z8tHOv6BvN+3v6YvVGv+h/QFGn/J379mHfAPCpINP2kIzCgO3 
 J9lft37frgE8GqAwk2ocQIeyO+/fybmkjKZcd05+ZF/4oDC3x+q4B9f3v7jKlj5WOUphvk38h/fQDN 
 R8g5aH0j3FdB+PWlObP7AyT9ZEnhEDFt/B7sflC8HLdibEfL7B5B6hQ/s9L5K+3H+BFc/QPHPjb8oN 
 DthkKTgmopmme53CP7yFVeQb/jypVj8jp+Fr5t+1bdaGNrhr4atWa4XRrYe/v4DxgIz1GNTMYPACxL 
 IRypf8eqrkp8BRffcjW3FwccnZOy5f6JWFFx/hFTTP5Y/NP/n7T9SyU/O9v3Dt/B+lfFBNS+66Udv1 
 MdbQvzt33nvnzdacDCTUvD75wnO85//+PJRNRIc/z15/Ors9+cEhz9uQVJnZkmzg3wY+OHkr0//W6v 
 /NPQnmf9f9v7FUcllUd5vi+Jtft5XQJFGtfmD7f3nZJtnRFkkr3/RoHzU0b/hvu9o18QfyZUofPlrA 
 ugbq/AXwbFrRyHyUxn4s5bbX3wvfM9J040T5ya3Lf9+iF8Tqv2uJSz89YTfhf2q+b7pGvnfP3dnCeL 
 88dXMbVJ6NGOn6e/eTWR8+RC29pIiXPgAio/PtnvK24U3Mymab38G86/n/ebzHzH/0Pl+qf6M+VdC9 
 bd/C/3PQvzA25l6ZBrIX72jfF/4OHD+q7KPo/7TKX7/U8Ef71jzFS/e26Uv38V8ANQHqVL446tbkw/ 
 vXv2GO/y7d/6RHa388V9V/hp6QZTfm1ckaVzWhvbm/Vb+GqDA1s3wQ5T3e/WPRFTR+x345sb/fJn+H 
 4DirYS8VX/5+639Jf1GLSflar32dvAMe2PrH3kZ/vaGbw+m8Ua8p9MbdzOD1psfrx1bf9M1X1vbTpJ 
 ZZvimB6aReMF4W5uOd/41Edc92FFg2299J74Z3umNN0+m+ya865x9nOkjhUaaZTlmkrCW7Zpvye1L9 
 qzjKDnrlzfc15KGtgz8Wvk1QYH5mBaUcdJeflIUVzuYivLpt08noKkkDZPynkBKcnDT+fT8xbyYev5 
 z+o2fdJdlJvGsG5pl2kiyOLHLDH77SfC/3MTuSxRo76H88zD/87b/eCib7slOGsNDsjP8+WzJs2G23 
 kLTfBtzQtIT/Bpdol//5X769Im6JKLeDPOr/+33aHxcsf8xTF27JlsOmvseoSSqf2pNes/DP2qs/go 
 CvzYSubwXB7r5wZMkSuwkgTN/9a9v/AAH6tDbWm9q9VqzAZubCqA3TA2qrZtrEAQNSIMb0KaSUOp6D 
 a7B1RpsVKqbGgRuAHCt66YJ1UEz0TB+L2XJmf3g/eRf3r5m7Fsyhn55870k2tev9ntOEpfEAUkjn+D 
 VBy056pv9jjq6ExvJffhww7/cf7nUuE+PKWWRNFU0N35D3j59NShZ5Ln5jHxvbz7On6z8/zXhQyGZY 
 BefSLv/y31P8E8fXcCn377elfunJFzGp68d2aeNHYSRcrVNx1CSdiUhAwn1oF3+Qkta4k8fbkk6heR 
 j5WeWTx+d2yfPtTzbtT79OTZ8+aabxGcz7k/l33UD//e6wf+uu/ZfdAsciwvcv+uu/7Pu5j/obv5Vd 
 /W/6n7v8r6r5oUZLhLUbCYlKz+5/J91Vyv/oPyD+JN24P9eO0sx3PhvAW/+b5QD/08hf76nHz6mWZz 
 5OQH7HMdTH47QE1x+D+qHI8IoiPX3O5xQPpEcN/n05YP972es/XMgtj88kdQhIxH2Lonq9z/9yD9O/ 
 HDEd9W1v6tOarUwn1Gf/mNe/EMUtj/88JNqlmZGP3TzA4qa/Gx2/X+pG/qrbvC/6hY5jvn0PQjfazT 
 y9vs3APjy/TZ++X43vvwlVb/8mTpfvnrxyzeLvnyTnrz3qJlAM7RMzT798a7n67SosNyC+jniY24mD 
 JJT5RODy9XCd48kTf+f5B9UKvHBe5DySVwr36ki9Y1a/pP8YdjHbyO+tmQJ6IWhEtlOMrx8dGNKaN+ 
 SBvebgE+fekm9SADZNYOy7gXJ29sH85uWTBtJzY225tu7pC/vTc1Y5KkE0Q0z+PUDt99FbDVnkxj1Q 
 /bb//zPG/B17Vvb8Hv+g6n8npN/PhWSIfX9+e+UH3x/5Sn88d00O/yHhvPt7+Z90/91zk14Cu9G3PO 
 XL2/Xr0PZt8f3yey/uuuHV13zrCTlLNGpB57/5S1Jwi9v71pCxTeD95z8U7luJG75KDO/v7P+8Zcjf 
 cuBjxjsbdf4SHMGHyd599PK+75k5UPTT+QP/eafF+D9BD8tnpNOPumvlMj7uvz1t1Y/C006NVOPI/t 
 kJq3QN/avgPGWfvuQnSDWu9ikZMfvvYUWvn1n/EnQ11v40Y6/o997p6sbv3+HvD++tvnVn3W/30zH3 
 pjh/2nvXbubSJKGwf3sX1HQZ1YqXDKSbAyUXbzHDZ5udgCzhp5+5lHr6JGlMtYgS0Il+TK8/u8bt7x 
 WliRDz+zuOeh0G6kqr5GRkRGRcZn1JyQaIZ43WhVV6ziGbXrj0l7gTAFfokce4O2ezvM5rCKsHY4Qv 
 gmwGmo47or2J6PL/rjO/9CiqlXswyIKse7w67UL2e9Y5KtrD4obwCLckbumg6ol9QBdvZjntJBNFw6 
 rUKG/ElM0DOe9/lV/NO6fjfNQORQHYdl62FzvbDpZ2sM0gGaJrqcEzDr+BrIyvLGoEfwCTMqAp4Q9y 
 RWACm7DE5T+YKMO8xtDewBtsEKWRc3UjEdWBmt3HnIbD91F41ckTz7sdrAJoDld1Rx8jw6jcc4j1OV 
 EbEX9gKGx+aJ6WsgNF2pu4aG6Y4RZksYIq3EZ7LFUvDRup5oLbBC4gT5O57d1EBuvYAv7AH8tBVAuw 
 1aQPe8g9HsK+o+ov+5B9Gk+vQb5Vk0FCs76UAFPCEAAsyrXF0A+CX7SZ+fhyPSCgDzMsAVrYuGCStP 
 w9S52li9cGuFhHRGTKzgehnX4NyGhPIkmWUuvxuSqgw8RdvDdyOVwiAJtmTjNLPqf86p2zsvVD6NJG 
 Rlpz/h9NzLsybSjhuTiCOqv9EsHDsjP6pECrMa3LNuymC6IaK97IhK8fVaGjrCEjvweCu2D0eI2A57 
 cQpn38ymekhFsBNmijxFF/qgV0vxOBFjVH4+GIB2PxuP8U38sb5CtAH4C8AMEwcm0MZ0Vzm5GbfKoG 
 E2KRX8yyJV+hhCTrjPwPT8sgZh/T2ewoqJKaQq0UM+VrSI/unvSiBW0xSvaPwcYnt9Cc1AUlVL0b6u 
 rV9bqqGLr/WGWHAYLVM7mDu1lh56G2JP9vqP5CPxMoMgEi5zfANIOeWjw5dYUEZjWm7jnJjeAnBajh 
 hSVX9w6L2JrGD4A8PNT9HZ6laPeAXBgMY3enLz82/Er4RsBfv3xeHqdD+GYY6o96E8iOPGvJ1AcnvF 
 Fld0cYluDeS9qJaGhnWFBZEUuVW/X0+V4GMHhSmcBkR5AJ2Dk8itgSe0WPyIJms5y1s0WUZ2YqyT6/ 
 ejj8WkS5YvBTgwNAXYyGuLI7GlYja0j8nVehjguY4y90rCrUZD58DCtKocd42ISkadRAFE7v4X/ma7 
 xzD4ArOyZzfNiOr7Ko7Mc4UDUWCZCN6A70ceL/DZaFvyK+phOxrfA1KkW+3jZQid4pOYXNRqa8wdAF 
 zmw5bSw1/1b2PjXE3gMRfokIMxzaPIcy6sWz1Gm8Be1wG7mCxkdkJgpjxD7hbqXEcl2ssZ4C2K3SAN 
 ZTuZ5f3CBbAgrwhYX0yJ3FszAGpXTNqxlJ5Rlhzrv6Ti5xw6g4WTmIMLfD62dqTTBgBi4xel4xoNCL 
 tv95nFsuA+b3vMK8m9/UKs2mixzb7xTgA5yUTcoRTrEHFiGYnlZx2f6UsvGXcJEhD5UH03qQH2xsbg 
 0YCrzIjhkbFsfr9SRd75iXbdaxSwrN9Lrl3/77d+3vNAYsi98juCJ3l5XAbX++uBp2TSaOIyFtIV6e 
 r/1F1m0K6KSO50QRpRJ8Yc8HyLrdkXXlQYj8TGwlLhF8cxFQWGJyvnhaJ4PFkAAzm4jIooHdmsLJBY 
 TJKd0bYe7e7r8dCHnfKTPNDyMFYGwaKUWE8qbw8EBFz6CZ7pyfH84eJ2VGCwi5CGecBOq/ebo5bGHa 
 38WevwUHZEoGJH8h4dcaqgxnZaXaGmDv5aT6WCwnI1yOgFZvNyJjoSeOouIRH5U8AIt5lj5IZd6mMj 
 i9iO8tSYivLiAomdwpA4u8KTGXUR9emgxZ36BgAHoMB4b5FhMzWEx6y8u5F7HAVjdIyByTSaitfuST 
 nfDBTJHgOONy+XwJaEWS98xrpiS1wkJHGG8XF/J5Mx6Tqg9UypAqIMiQSsOkMHgQY4MoqVx4Oqob1i 
 7zxG6w/l0lsLeg4Pv03QCiwDnuBA6exUOoulZDgc1fn8pdN9djm+jk99IzNYdcf5kPbrgS1jx97U8W 
 M7nCK+MzkGfSukj8T4HqjQZV04hfITea9ghsdFqq1J83ICPCBPP1RScpeQw6fwpOgYac7sgskW0ILp 
 coj1PYXhQ/ILCKlM7FCaJGMGDef5lCWcUlu0vVINcZwqtMfdp2D3mmjNN4dKNCPq7j99F0FEjGyboq 
 MnEl0JOSP+7nttQFBtredJnRQ3/oKfFYZV0M77fickNsJIakavlK5wqSNgaNfj6dSBhLMDE1cPEv5L 
 ey4LGm8G546nIu2uqBesADFj7YmMETHvR10p/rkcq/G63NEdd3tJ6ewPpf8oRkKi8QEV4Q0Zia/+9j 
 XwNIJle91jOyqK61UlQgW5uaqzROY0AIulhwPfqBgMUhzTBMIy2gXxQK9/FUwNnGDo3zArYWvCukNb 
 QeB52k2CNbR7QBnj569Hp3+lirbRqYcTcDO8Ya+0xbbpVnQZKaO9V3hgRpeVK1AIyaIHXv3gNLfhP0 
 QmjMlUsRM8ATOvlcgzbJ7LmHvXPYT9FXqtJqE04FUjsx3aJDb0eAYtpt/UCL5+AZR7QEdOPzpafdso 
 tCWVes+ks8gjELfyOKCNQr1M040wjQRdk10eXwDoDpxlJ89FXAuwfNez5j1r3Lnq4qsm6LAAtiqpqL 
 Qq2kGgGhgrBH3i0slUPyNFXA4Y/at5L7mFlczbk1RitZ9hCfIB266jHYWnjghT5Fa3Gm/E/3GEW2tq 
 e8iJILZpuIVcWtHdIwj0FuLXNqPaqY5PvjlSpfAytavlDZI/0PzdrJSZxVRlHFwQmZTARgEUVydQmD 
 //R45w1Po48ZhtfBOSyslx1NMDLU9LY/Q9sgP9J6J/tlvrS/p+ovhvRAUhmawWUjnd89qDiYGOJwUw 
 yWIytPyK+7G5vAOxXr3/xwKz4xw14x5+i0xwV6gVf9RdJhN428E9+OVvglf909hjv9Ui78GoK5d6df 
 IRWsA7QVr6nlgtsV6ZcscxrsNwf42b7pwo8P//2+s2rHtlKpd/DZVeN4qu22KA+7jYdkTJj+jcPSnV 
 zt8mudQWmDTasv5IbM93nGzPcFRtbGWit3dOl/krMehU8Xp68eXP88mPPoiH/duhgkx4Nsc0tuhtON 
 lQVLw/NvXP5APBp5QYAOjo9/k8hjG2cshkUnBorFp3uy8nGmmXYQq7z0CBJDc+6Js0sWxDZeAIqPDR 
 ucWLz/uRTXg8rzrDQzbpClfd/sMFvukFepALm03n5UH1QJSxU3yBdjg3bUbbaKo8Iyx8CHw7dYwn4D 
 k827g0VxFStgdXi6C8gND4I67HCDYTYH1eV4eCWW7BCCxdYCIfQ/o7Uk8ybaonyOIi3egjod8en6H7 
 AnmH6FfsaoOF/61nbcZ1Iow8X01nzefN5NIazt1Gg/0ODjV0ubgsoNY4G42mBogWi7ISuu8kUX7whR 
 pez6RxPc7HAR48y+CW29+ejGzzQ4cHpu1/YJv9yChLZAPX40NLHC7kVLpYzbCcfKqt+ATeNEo8p9II 
 5ALbw82R6PYlwRkt61T8DXASEVCb9dD87mM5uZWTRMM9n+FteLUaXatDRLJ+f98jWMJ//Mfnw8ej0Y 
 xL99fW7ozeoxHiKdtZPW89gz7HJfgGYbRtFxNH/jr7+Qd5Ef9SS6A/yS+JvfE8o3/HmQn9995G/kg6 
 Kv4ocxz80aZQmX//CXwxzYf+WM1dVPX7F35BcyrfSyfJHDVDn9cfjtzgltlBV9sh0RUpPhEUno5HBG 
 C/kfpvoJar/HXXVx+iso0gJ3tlpCsduY/9Mos/5LVCH/Ly/HC/Ev82xI4JCRC7scrHH0VFDTGFITQP 
 l+4vFvNxBbBvHoSVpUWc/OdUpGx2RrjAhbMdFpsFyOWgOGmP7XPyGpLNT/6NGhPMDVEaItppoHPxHj 
 Zp5n89foeiaRO09fpzPRsV0mH8AklLg86ftZtw1dj710hiIRtbRzL+9x8VtPXJ/BDO2If9HTWupZ2g 
 7PYQB3bSaj9t7j6FupByqRJf2R026HvRncoPizPePmn1Rw9PT1xxkbl2IvgsHGKgOBPotbdcTKgzwQ 
 NcpgVNs5o39H0YtJADSLPxaM9GRmHKp647HVDMajy5HCz0xQSQXrlAjkX40Uihq1iP/XvRqtAzLXk4 
 vZ/05XR8jcdGUj8oeKIrE/m9sIdSffKbb7RG5Fo3kSiy/EfcibVpW5P2FDXnoF+HGfpQIJw1uJPqo4 
 LZK4SPAoriDrbgWePWvn9PoSqHqVSRGq8rOA2H+GTELlgi2HSztXeI0LUp4aNxsm8H08hKvRLT128T 
 brh2xssN2/hA/SZxDR9HALmyCR04hMuGkMt2420knqA3tmPIc3MHwKHLNNSFT2IZ1NxJoDj7G6hLOq 
 Ekua+uYH6opoKsAnYr4VoEcBkKnLI4kg3FRAeIVV4iVRIWIZToXlofGP73m2ZCtqlj6mua7pkcFN20 
 +K0X1c2t0Ml8anTa1pW7Eh1bqqnJWNzouw5dlfzhHZrPcZbCMdD+bK4gpSKrnHSYbUDSRXyjHc+t1u 
 4YpGCeR/0LqxHazllmtTJpqwWOeNNo5WrYmfgVvi5zj8GIfRQYwoiVGH5AvBscLOESwz67hsRn5sE9 
 V3CJadGOrgCRXeI44YdYUWyiZj+o2QkghN3xltFBDg6OPDihrU/whPrxQuGw+IOWDozAjgVIG2YQgM 
 Ozlh2mDyjomUwhAZTpNzblEmgvo9SDqjvtVgRb2vSbb6YZrUG26q4US5NrUBWsD+TVDuIKwu/NFvsD 
 ZpNhQGVtxAUyvPpNWjStAx8TKeINeqVZ0uQTO5QxVYljP6dVbp++l1+k68U/68uyk1QjMYDrNrrqXL 
 t9Kr4HxY5DhYV6XZIY5WhgLVGfmis8w/aHD1To+/C4N3tbgsaNx/xAkQmsmLT0TYqErLnFW4QzNAs/ 
 p0gRC3b+A7hGY9TDoO+0uMWZxfI+RTKYT5Fs+ATdFgwHqDzwMMoDWgITpUbYGgh9qkxCCrEJ3LmhhB 
 s6KH+KkeJtvgPMyDOb9aJ89BvauhPX8HlaFy6/FXCrvjY6eET++qxlVxCRio1D8BDqOrnv8wiCCkZ7 
 wbagjs0pWA22W/+MNtwNG1xqjwC0QITKAQjI6LLH59BXzo7iuOFwSrAlSTHGtoFJ15Vl5kc8xIEJPL 
 RdqXHhtspbtevEbjAcQYYkGg9Ni0RALGuAeDpC8k9MUWVEDH02+9mhmRw2BIJag0Q1F1kEOWy55fHd 
 O4ly941evqj9Q9wTwF4SaSst2fzqCiKoQ211vQ9807KpoGvTM7qLrCUrI2DKeKPM85PtLdshewA7uH 
 eMblQyWX0TKlUTIgpyO8EIJZWbB1gmOsnznJB/S0lHQDjTild01niID6B7a3LZCIQzZZAcn8119WES 
 y8IYjTQCD9om65c6vp7CG88doU0i0TTB6TjwAXbKrm2Ya5mMJPKJRRYamxpHX/wqjoBA2X41oRW7xW 
 oZKow5+6zqyT2oGbihbiscG9ygl4NvdnZGTihFbFbAopWRhw8Q8SniaGk55JgHchrhRxvlQ/Z4BR5T 
 Pr/Iel1fyF78uA1HODgnSgYBDZGvwUqJrisTP2YneTaPBuD+6RMM1NVwknnO0k/WAWSE591hlUNKlS 
 CVUmZbFWnyMyN9oWbK/aGVJu6a1tNuEzpoHJ3nvhajeFBX1OfQqxJ4uF8VomEdPW+2dnaetZwewSel 
 S8wwdyftiM640I/3lYtoYklWEGWN/cluv1xdsnPQXhgbZM7KMZwRUCqsXnEIcrxunPSTdOWJlU+8g9 
 EANaCpMUV0S18YXeq12pApagrZkpJ6oGDuEpUqkouNwQpwdrM9uezOdzePlhCYK6MZ73bLfd3nlVVI 
 AoqAUG+Z0wpHvC8uEsa86mMRCKovpGIt9lWvIYtKfAdlCDTWI5njdfEVxa0BW7WA4tq7FyrBWmXqpF 
 BeF5l/l83O0L9WmDnRenZ8XeIoakcXEuFJt21hCtsCMS1zVOdYUufBOMj0hdZqtUH64LNoCUZr3mGY 
 pK2iQz5XIjLK1J4BNDhRJjTuGonY9nleBpcMA6GqG0/LtGJtx4fp/p1RjO7iSnGJwJSBD2Z2nq+SNL 
 DNyRdAKmgoaMQJnyg/Zgla/ECNn6wbpjLU0OFCHQUk4TgIOU1qy1H/86kVUVrk4PIY3cwDbdJ7YADA 
 YHFIQxhvDhFDOkqKgaZlX8K7tUpbGrKpnOk6+tb7qjGg5ToGJN6nqPLrX4ffov+62eHOr70OMH7xlB 
 G/ZpftUktv02mO/yB7XNHqskJRq7o2cq6Dg3Y0dDCDQnTgIVqjh1vQuEnJlH+t9vV38SRR3gQa/wmI 
 YTqMsvttzqLZMEacCMjSlDZFG/UvC9obdgstKmz0jZR09osDH3j9S7EVlk3eBi9tAJzRSHew4LKTr4 
 00QSTtC+C98TwjuJqhFoH4r+uMjUEc5ABaKTx/gd9URRvLClPhoWVMoNcOfBn/w2c0tPru5xe96tPi 
 I+r8Lazh8EsEYWDFYfdRus+OMuiTQa14KhNAQoDtCV3BxzB7VHrIbKJXWb9L7Y2xpEqHhWuMMoajfx 
 t3/VxCjP6A7yzBeAAfS08qmCrq1io2p4GDonSeIBZmajqU2J+274W3M0JhR9NlSy2Ybbwaz9dzPugG 
 Ug29il2nUQFHLDsApGgxG7UeRUil5arGeUkTgrXFeIGur9fchjZ4HIKUYlEtg3UgSIJ024iXRc/yUt 
 5JuMOy/XWrVOJ5pHWXZ6Rv4feP0DT98IlmuGrLBsp3oUFCwNoFBgx6PK41szIAC02Lhl6i8CLPoZO/ 
 stqd3E8s1ctN1xUeHlKMNhVPTDeOP+M7IcAFZ4RvkBB1aqoYQwM5YZELJHl0c8IklT/1RY3qBj/mbk 
 AfUQtBDYe6JRggZV8b6qSbsSk2Dz3hYVToaBQL8984yN6mP83NYiPno08XCu7MG/r1Orz3NWibXd4b 
 M8m+UJ7EZ+zzgfoZTVCAAFOoDdJMe0piUVtaJUsP0CEEC8q7W27IkLMFqUBMny4u4dD66EcsC4n3El 
 BLD1t46YWp0z50yQLsrg//gPCc5wBqlY5jkv0azut0aL3jXzMg8iwPRDlDgzq87gb3RpS6Cb8IWmL6 
 paKkLXnXdrvzcuDHS7agW+zBB3mH4TQGC+wltS91r8GUcrx9FKGQSoVp9vpz4GlPh3uFNx9oDXUM/n 
 DaJG6pzYYGKT/vKymc4LLhPoZkhbbdlFHLdH3+uk0tegsG21EAxfCEpL+CFBJGBR3RSQCnXagRGh0E 
 k8YIeOhfubYEhxG5iMQf5/dh/j68X+j2FpvQaQO+xW1WAQlq6Bci77NbMhIdTt0KjweABNHRul4Mwt 
 pQOjUvJEShVyPJMHdE3t2lU758VdQ7NhPO6xewlyJ/L05Y8beEBIG3sUEy5+s1t7JFfhjlFluSiapL 
 MJneN1ctsPoVigGuMS8KP8fLy1QD6xNJji0CdTPLHi+spBfChkM1ny8lwTH4Zy0LCdAClmQPxEtNPM 
 eccoGNZ31C0YnkOhMsQKHSQposQpU9B3KKDgcgq4ak6MbqpZypheETSOmAxb29x8zvAhYrFX10SSVD 
 hDrOcCGD1mzzf4DdaAMTxDpqfq1d6ByvrEwGkdQFV5PlEjD6l1AXI+/8iLRiqTHk+ikb6SkCjmJRas 
 RdOz9bkyhaWM7ardGEWj0zaDp7t9+k8bFZa62TvodlAvBgRkSLqY7Gkmuo8Et1TQE2luwyJW3wO9oT 
 SFhouAmKBCs2iiiDLcOlSkEsTOBz93hINkqt7aaxt3bQ1PRuPPvWVZrQaHvWBCHveFCslVA0wb7Qhs 
 KndazBXewgkyhrNKPE8uzT//CKfgURbtZl60FActpbY2D15tSE9q+ASK8JYoi2s6hwul4WwZlinoH0 
 PPKdQdZFaMRiJkGPVZo/Z2GsTbe/xqaPSJOQSU2lObGMqsPcJVEkA/WJ5KHffQcsPNrogJ96Mh0VKe 
 tOScmShCzK+TlP3BuxRv6f8qX3fXWR32SWbI9OEvG8rRoQeFjwofWUgdBhnVGf5XitENLFFSyvaLXd 
 VWMBBE9Va69weVmNVQzK2d9uZy8s8ioJuwevwJeTEhGuNMw6AfwUgQsqge8AkCI9Qm1Wg8cFiuROcV 
 gHCdFqlnRzx1pZzz2JPkHeR20XTinqiGK6b27gat3Tbh5k+XhuC1CsQR2ieglI9SDgS3XqAXJYULWc 
 YEPoMrXIeR2cdzONEv0BKQF4uts0+56M+3yB26ApRjsS4yxIan4+cacYjyDxMMz66vpQBddL9bsk4l 
 HvS0+zIRIvYdAvQZltLT/XD5jh2+7vdALEvciDHw9XlZK2oRTGI4mrwI61CxNLQVfVEGiJeuK4bSlS 
 b8NyZHZduo+W4lGh3/ckWCwNWnIvq3pfOMI8VxTEokF3iG+DyZY+1VGR2io2HrLSwNdxsvCO4VdoUS 
 JdnReBaS3V8cxsYGDUlm4ZLlhVoxHhiYTzTNtgwVVEapTvLFB+pZ91vUWzwuUdvNGhQDCBUemFmToU 
 jH4jNMFvGU+U4aJEs5lTIa4fiOcJjYtuhaBxSFwrXrrGMEaBhMWaJVlzL4pPRBq5oHPvMf4kmzJAmz 
 DjcLilbZxbuiaAEQJyxRT5fKSlBAkMlARlhppz01Lh10KILU96JWw6GEZ2Q2pva2l7RlgIVF3UVAdx 
 OJ3UkPi0mIi/QU/YvrtWSEuUA7TD0NtnqPWLJUeyGkJ5m+3sJeXjlRdZKzLhMX9meJV8eLdAUB+OvY 
 EYo8ihUUZgPjKWidrIZ5hhDEqSQURGh5r5P8oEWKs/yT0sEke2rV9cWMePxWX/wmXJb1LhD1r6KhRW 
 6S/ULtBVO4Ttf2Fj6SbxcJL2imSsZjom4gDnV3EADK+ydkCpqGydEsjJsqQxfXDQixcC1NjCCJc9LF 
 L618xdZjRCUAbNytA9DH0ob1DpI4tPWM8+w11lcUWy0n+zTumOaD5ymV8oV1AgVVEWnGr/yxLoSuii 
 nMrfLQEFX0FF6h6zCBi+EzdrmDhVwzqjkykbu42Qc5+Np311jcz9is/F8nWOeqWiMlhRnK9Qs+VNMG 
 2G0uXggepZGAbyx9MxlcPSUlIQN6h+iY1SFtKLRGsgFqieKJHKRoe7LWErfYSmGHc2kZzDmHczXeT4 
 zuhBBD99o5BKW/oqUCp761jFLsW29AofFNeWSKQXr8K7DvNOAmZ6elrctlRqCs6RTC+FoWsnd2pB9k 
 fk7bxV/C2Trc/j1AjibccBALRwK0k28GLbrEVCIJLliVI6iaUU5PczOqOv5NskAqut6iSdWNW1rAl0 
 br9X1TZoIa5DaLBLTKKCOac0gvDmq6pbcpozRNoZTQFu3DmI57vI+WyyGaSK1XzEGGz23s1AAPCo1m 
 M4tiqK7DJAUH/2p5gubMCHymYs0qy3/Ii3oy8KnHxnCKdWvrfZVKl/+qlW8qfxU+mW+88jZ/qNY2Er 
 poCqaz1irRTzGWZCvHqtqw7MuDO1L1rQpUFToyCtAXBrsBmgrjPvmAFzf5LBgTyEeir0xyUP/690Gb 
 YQMXryFW2NGFRiVsaQqFpsaT9nkDm+P6d5QTY3CFdCMQNyMHQdshZ5GSbtmnHxiJe7BXWeqZE4q+4h 
 CXRJuqrAKlNur0roqviPULvTLlcN1hVUJUxjdcBWr5YyCmQ7buAIjR+CdPnIKYfMijNvRY147jVzFJ 
 7P4fI/VEw0GlrInR4YKxWJ02af8u+guwdCmghr2VThqcSduXJ/vPegDh7xSp6sukYO6b9NesyqAIAM 
 eW7TQ7TDz2MjwdfbXR4+UqOXLVJPpKpHuEzCwLHV5Ipb1E9/y6IY9tpFgf52ueWE/QF0tRa/JxVfHW 
 tAe9tfrL3rANi9gE/WMH09T2Y+w9SpZoSlrmh1EMCBUhQ6EQtZzEqiBJK8eOxHVXSmUzPdAPMU7nla 
 z2bSvmcjZZO2e8T2FEMNWCC0KwGvaLXtmmjNXtVF95IZdRqN/5fNpQxtjSoMUc9WK1ONImp7JI821y 
 lShYRueBEuskavMjR0iAZ5GaPeh+tz8ds/3wCvbw9y7kaAEU2l4oU8H2gs93gFqPsYGn4x5JqRSMA8 
 BbvQwZO2jQKH1H66xj3nsCN1KqYInhDMg4uRcmFPKDxzlFUXGtezY0BrX5Hzhgni0XiFJW1HSQn3Yi 
 GU1j/ruU6V/TkdwqBl6RMg6GeTIJJ2bOZGSnpBbKC7mwWB6pSCD7W0koTuKpRCs4RC6mUkOeG1Np/e 
 EvvtPG63upgST3mg5Hro7A8jCUF0VWIC4Fryvvw5srlZrbKXFuzhMcM30xUiwvEWIdCo/NlVMPXCL6 
 dYUafFaLJm50aCU5ZpTSwEzWCVE+/EL6/E2OUKsc7PhHZvORJimKzvQKrWJtpbDy1i7gppFVWl13PY 
 0gGUb9vi0Tb1taZRYRe9pqw3/PwU4CFLQJsKdWMZYlLADJsIo/Jc3QFVhInKG7DnKT9jfd3fK8Y50x 
 XXr0Emiv+W3FGMsiT7eznL5akKPJdFrNKDiMGSYKhYaScsEo4p1KRbzOtRQRvJYvOOd9xTQZvWJ76a 
 HhMraNis/P88pwq/ylKmKqhT0q0pWGGnbJm0DxPUe8ABocTp0mQF2xe+pRnF0lpb+Z3HQHPTnn6ZR0 
 R9f9ZGqU3T0YX41IlpzIHG0MXTLZU6nicrUhoEBZdxGWe8bNlX6sqpW6BbVt2hKokfhuEYa3SKjRw/ 
 r5GPLhc5NobJpEDRJV1Y2dPdPJ9s1satvlM7GbjiDlS4ClbplJwoOojzfu7Mjma3DwwNewzSpNOdyR 
 NLVTnbKctY7y9HHxEAgdL8aZY6t5eorTL2iQW8AhqIlLJZlQ/vUt9P0EVr/UfOFOgp97oygtdL9kIr 
 phJ5OK7Yv0hemdF/KEEIRCxFwnZOj2HaGbpkBexvZht354wwqU3WojdXhLnyPJBONwltRGiJnxiwH3 
 vAMrXAGVMwxoR2haGWZziWcZRsviSh1UFcyGSVRQw1RzGdHcZV1iee8olMQBZMihfeEChjEIFANdis 
 i7chCVXuqrNBt3xvXgWclY/GBpls2qmvKLM2pcEKSWlw5c1vBsLT7ViH+W0J6reettOsGylCRVevOS 
 RM8su6sdMMV9Fo5daW28BFw0LKNaoxbelAcFlfxbpWcXRWAg8RulxnSOX2ZT5CT95bUUsIq4CuZvP/ 
 a9emmLEq83h7D4l5p6FbO+6MxRtEVaFpIorRiVVBlXxrui51p+LuX2Fq53DNfoWwFFOdyD67iZR+DS 
 6HMRSlWCcQNzU5QsF6OlwmiqTAtkZqmz3xYMUruEW6Eghog7yfRyKxVMZKjCdXE6sRDicNwKDgYl31 
 pnHmbdbRaN8JXoPo38Gpe+wwXHj0JrqERIU1UQSWEzS5HAglwZYDf5dggl6OCEjKGGTnUPMhuKAm2I 
 DzgSLoI5jIn7E1WlBjlYty4kcRVqyZ7JlqnyiC9ndRxFqQclN0tI9rlroCuVExRXixgJFtBYUZtvMh 
 RMzCmCkKghqgOJXGr1HTRP88XeouHhvofxSAdBtMQd4GUJRjSKngRfgLke2NpwOn4z4owMrJD2nLrZ 
 YVZCRXLaGSg5i6NE9Wylljh1+Otn6Lj/3rfaD3Z44BsbJeKiW+PLjCQ4c/ItEcn/8LLHwyRhlSQgpO 
 /uhwt5qNR9Mt4+a/h9CrCeO070BqGSVeH1TC6aj/VcdYKffQNOW2rAndx0R9OryUV1kIbDO1s9d6fH 
 vc+Hp++xdXqHf1y/O5jBqLfZLGFmRr5m3mPs/qQfb2zH50e//31yW/89Lf3v5wevTruAan5CE+MAE0 
 R3mtpM9Fkl34oZRQdjPz6jOR9+s6DRvdc3D38PkcBn7+SfZuR0OHZTvNua4t9oXglTVCwitBkW5IoU 
 mymAJa1QrT1cDj+k+hYhNy4Fb4OLb8vdAB8KK+BjIi8Q01ejfLrrMdRyCQIGY2ZApDVUgk/prQ6tVQ 
 NTHC4ln4VDKZXFHMsaSa912/fv9kBoBXFqNgZnH+Kt2z+Lut0SHLgm2svsSqKijiqHQpgzlpX+g2sM 
 PDNYqJMkp9o/0aJhBU2giVV0JJl3N0ybBesNnOPtdTmHfkUsZ4h36hn2enebfGRPh18ztzp9fQC0Ey 
 UOgSHEFv9dlRjXZw+xkCrJcShU5tGZmnG3UrhplT0RbMb7KLskJ82GCaWMz7ahjbjR1O0Dt0qsVVbd 
 mqGTs2nbzCNEvIKTst2cGw3VUz7LRVePEO2CN50FNZ14wOBqAtfgTuyvwriXINngW3x6IWLoqIcsQ2 
 xHMvUMGQ97d1a/CB72mp5r0lcxldtHp8FC7TKkr33boqqV+h5SCmgHus8yUQt51fMIYKoeIuqzHzCl 
 A2j311OoSISS3KL2tnSB5AeARaHPVuLqwfAUM3wcNuhE06gER/wGwUVLqHPQQ9msdXWznDU/zSZFov 
 RoMi+fk5ZX/JZdOlUyyrBG0DjutcNnooHin/IOt0D5qng25axdrdt6jBNxdPWc2vCuukOsciAYPjPg 
 fV42L+Vp48ft/fsNxfT5Vxe/aW9p5vkQRhx0h6xCzUOVh/HW66MlkmpPkVFkO4UMm/ZV+nQcwao9cz 
 Mx2qlTOatsTOp7fIIEuuFIrrOQ7XDO4ruds04SFLfcj2zsHRmibiqgaRjVbR0XBLs9kH2HDfJVyQS7 
 B9qwtTePcjQNcgJIItKtynQ0QcZkzYdnRZaori0i9sZ8E6cA7sQq/AFBayFZ4etZtPvJXZnEtoSlsK 
 vjNFGvZSG6s2XsCwOgROGpNYtrXSiJHJnydEBU/GXJGo/EDgH+1N7QyGjxPa2x8OogEtL2Q8An6uwR 
 JcIbR6nZGa1exDCLS6gf9rngLbC5W3E1J04rbolQgiMlswtSr6ULWWIbm1F2CAjt6ra6EDCrBPBvNU 
 nw5Z123JM/yCYfVIZYBGrBxoLOQM2ebqEI6fEJ5ZPF97jlLOpriraAb84EgYUOszU6zj1eFJgSmbUa 
 kKAoqbLfcvaYVtbiqfP/JZK4yP9AflsKOHJMLHMRwHRPcx4hA6pItUOj/gBvW+0UmpkOSNqpWVS1kC 
 xXJlhRG6AaUE5ja44OxLeWNUMVjsoYOQld+d5ihvYgJWrlpB0o4VrxHIcLcyrS69KJM0ChZpDLUBZL 
 A2MKg0MlFygBWtoUcsr2iUQHbgSRkeLC93trLW+dyW8VXXsMqDOEeadyzxEOX54H/c47pYNuzjcy3r 
 UraDQ37ATdace4FzJC8CHVIKx6EFWjQ3xVmBYXM0cl5UEJTQQEehKC+gg2aqFw72g4WOhf0lD8udtg 
 OAs1RhKPIlDe12uxCXLmi9xHldxJkI5kfFup9+OIP56eCK7XhcEs/DKIUlkVRfqPt+6rde3+eYy37q 
 /Vx3pk57ioZMGQ2WX3arCJ19p4CDWt4PJO7SFgVVC4rI/zr6hUXahgMoPMm0Y0uzeb24HRrqEhsoMA 
 p9x9sZwPABXbgo96YALoPYADDsAVs7B19p0M7wEXFsqMcTAfp40d5qxwz56540+qNMynMxZEybkGf8 
 +8Ai2HAhYs3KWul8P/b7vlOaxewTpXpSdW4i3qil4NfVeQbk9JNwibnZnAdL5ZQ7YmLlVt4xGNI36M 
 Lmbp9Fp3mdl+VUbo7U3cuL5pnM0Q5HLo/6wT3Z6i2kEYinpPUn3wjrM05OTt1X6S3qndJIKPhR6lnW 
 Ow2Eu8SFcHePdfVlzJZe6A1pHBsoMPS1eb3pu1yzJxSCRP8jau6mrXtI+90YDaXffs6/N9FMlEiSwm 
 aq0jFa8nwzND9j6AJubxE5CLqVVLNjwtGSWoFub5PlQGqM6FJ5MF9uWzhrPnzv7myodZs2KebNadoj 
 qaCcljBfq0pbXU5/xmBJXj3J3puRufMCC94tsN5VOOijGMyWYiDeIaP+2DXRIOI99GuCykyK1HhAmZ 
 s0t3wuGvOLZSlMbpdsGE4uUQoL6qsjRAhfUm9+XxW2GJhAMyIQHauBvaUEb9sTkWVwSBaA9XA0VWyC 
 k/OA5G1YGYNhqpuSaEJBiLHWr8p+z9brQH0i2PPpGBr8Yatv41e/cIIvbGR68WCm1SEPHowxE15z3N 
 p2At/Tz2yip3WqYjJKmuERGTT2koa9BTJzPpnO67lnOigXM8TLCfKijM0mHi1HW2UIbzkXAixRJL6b 
 91Yl+t00yjFKO3zonB4bW2832fqP5HP7D6yy5gxKKPVuejUcD6w7qH8ti+TmPfu3f9ouLUa2Ibi/6t 
 89aj1HX3SCl8LxBfV/t4nUWPxG+eWfGyUxEAbTzzwKnAWPJ3dwxZ7cLtHLG036SX+Ot1nJxAaf2UDV 
 Y7PA9GY9qAG8wvhefNjAkfd6cUu+sSe2PMZfjJQW2k+ib0Jyod8gAcnHRXzgQZpO1Qoe2sOaxE52o0 
 c76t+NpHxt78/rl8bsPxzuLGwKVucbTRrhR/WjWH8DQ38B6TYo8au9gKtebRXwAG10leUL1CDQ36eM 
 NItIQilMafcK8jaQ3HGLekyLHTKaLPHp38hE6jq77BeVWHsOaUmIYwGGx34TGOILRxWhGwR0BKckCH 
 gMdG+ziTM4NEGz6HBq1kOQyFK9hmO8weryZEh6x6XhqxoHAAtA85vTQtNh0qs8PIpUjhKJIYjADuWC 
 D1mB+I3UpCn/+lU8QiZuPPzx9ximDFJpyDBuMe6CUJpjigzAHEZ5v9qBB68IF87cAxVyscFx6TIjB1 
 tN0MFgX/cSbFDhrsianKwmc1qjgOwq1qNawOR/19Dz6W//Tp3FeQ1vlxbxPV40FZm4gNavssfPpeDy 
 9RozUqE9t8HbGbjjhFl4E5/MzGBTb8Nk4ejEqKIoGkowFVjjPAUXRABVYqY8X08s+3nli1LhhXgygW 
 k598O7iFwpp+PITE3ADOHFvAIiBSqWIbNKSpPwGdGEHM8kEzvlxOSNudJHPFaY08GN2ij05egVFEE6 
 wREBXgSil0RtMTf4WvbZ/7cPWKRbRe40pR6uIn6JcNMyPxeBiNPkMTOKooPtcJiC4LgtDN4S2kSAgp 
 EtPiEwcCwQCFiL7O5DMRgX2zbM3hIzrRrhtdqIP5KCY+vN6vrvz7C/R76MJNHmKm+U9d/6Bbt6YTtG 
 a5GfT6WdcbupqF71A56PZ4u/84PUw2t17+nx3v/VsF8n9xWIxK9LHj6+vr3c+E8btDKaXjweAqY8XB 
 IuFAsXjz/aIGs93G88agHsN3LoNBkXDBsX/8jrOdMfKSoFnoMc8GuJtHmzVAkEH25ApHCyHS/OSSNp 
 E4oeIYiiphrWQkujDr0eN9pN9nOrZs6f99tN8uN/a6+/u7rafn+XPnpy3zvb32/mT1uB8r/n0Wb/Ze 
 n6e5893n/bPB/kZfM7b509a58+etNuMIC/FORI2B5F7iYtKuZ8Q9TGOmEIyMohEIl6g6RoC5TEuPcw 
 MwAMyMTR3DbiOiDEd0vZZYKhVIHpolkxbRY44QBVCGvp5EPWpVIMMNoQNEwkRlzQfg6xN1JyYkAPZu 
 DOiXxdQESOvEstKdJioNR5ASEdoPCJLKSozNQcVof15zlH+hDARmaR5wU/EO8ychbiN/El0ll/0r0Z 
 Ic+a4xRQ9ovO30DjAhzKRAfJAxUMDg1sX3vlNl1pzpmhnt9Ae7kaNQBr207nQD5fs6tNxmDNbM8JLK 
 yrUEOsrIgtz4EQ4cxpIeOTcA8wGtGYoMR02mkLzxgGp9Go0n04uKWdUa2e3vfPU3cVwcH6iACuC2kM 
 aIebTW4Xg0UtiT1Lpj5EBCgd6pdNwomAATM575k5Svc8/jRYXyzPa49zc43AzHwStgZCm0lPPLvIYf 
 hQuRXB/AbxNM/YuHDzrP9l79vR5ft5sD57m/f29s2dnsB+H+/3nT/fPm/DkyWDv+d7z1t7zYbN1vre 
 /e97ePRsM8nz/yW4uOGmWwspzZ62WRqW+j0GfgCmShTiAxuyE7dHwFlgmOF81jM+X4zFbGsA2RvKum 
 oWtsODTAFmbKfr6CcodaaaJvCD1megShr7maNBMojGB0SgUHMChnqvNzK6T4iItPE8S4DGooLKOBUY 
 kUsn4GnhZtESuFVo7JwUcn06witgkej8il4PRtNB1ERmiy9kYD2nu294pfKBDW5oBQfisQF48PvW5D 
 rvZYnCxCeAxLV4Sjd5K5y9seMF7bOqSmVOG9CskXOSLSQ6bsKsuR4s+w5fbgb0p9JnYGqLaiuIQq8r 
 EDyZKoDaMrGmVKC5Sq74lX+SzUQFEpTEGbnKMkchG5xQBSBp9/aqQpRtNhqOr0RBD+AtvLIwEn3ULP 
 OuI5JIRjWKjKK/lQp+QyMkLiXsMdHK2XETLQvFJCEPk84mbknFFqJZF3RiQ3hwocK6iKTPo3kljMnw 
 mRkj8h9NcWQmwMQ1Uga2TUzZWOFdpTJejggoT4RrfMmKFGP8LPIJFzCI+UE2wgOHTCaePOib/zFL2u 
 TmKfjviUojCZPdDxrPEgo3mZjXMhtHHAw4QmsAY7YIs7xXqEixThRejCYDTsLaEpCg9Nlgu6J8BHsj 
 RNZnOL/sY+pWUjL99/Gvj2eM3fyXhi1esL7aBSHDQoFftfLO5rJVUQNlh3i36vz6cvOOglLyXFYvJ7 
 KR9ihq5YQfl/L8azmfQ4E1NJOEgusz7KKgPtYA1vlWZ1WaU3xOJDZz0VMYiKQCy3t/bz3ovT06Py+p 
 SR/9nmX50aldQhwbQU1qLrPld5gvqQkYNZsOrpJBO5T6jDtwJGfNFZQSpbRc7nsXiGrUMq7afoHvFV 
 TG6BaLz93a79XNEJxewUEC2FlParsWCBWyl2Q6YBJeZ34FGbEv2Yx4DlQn9+eCivfeYix4I5W4QG/3 
 26L96J6evjk8/ZK3mFnBgRRHpZLmkKpYlInND8nnu9epFPj7HG8k4hc2NXq87+hVaIJbtDasUyNiqD 
 vnOzUrINJXBAh6ROSo/JsRaYQSqLz03NxvdwrjXvbev3/Xen8I5lT1t4oL9vd16nvLexgWi/LilVWI 
 CAIccOb8PLY8V8aSnLdV63nt/dHr87iOGaPD3Fb3WIZjFfBxNIH9ejsa4fjosC3L9RFjOx/1PInkAk 
 Trj+zfVE2Lc8QeKKSVPTo/fn5xi319raHA7opEXHPCkdjGao482ZW1Sz2iLAdrreAD0vHTZzXULONY 
 W52zJTbUprnh1k5xRqaLF6z4qy7y6Ova2/+KCJX33cblR07eqILc61Ajm+V3XAq97DzU+/hjOlsNP+ 
 cIyR6enY8z2ZGZ6tyXWule4HuejMwxPyHdDmGImi1pJ1NK2m07G2lQVOQOKsH3mmA47rWKklascI7X 
 X+WuCV2aKvIJMiU63zqbg07fDpTtimNt1rNKwXgeaedTeS/F6oA7ft1sx/CR70q4zgi/A7pAYz64X3 
 K4MAMloRhRB2To45KG7ZV0MkGM3px+Q7MItsgNDO0h+t5xwWlDscjgnKHPBr7V3v9eS2rtj+PPh99p 
 d6UyhiBeqM25MrPuiw6jVbjapJxpb2cSiU/t48vbo4wkVdonG6o7wMou0wfXa+9f//d9HvQ+/nryHI 
 f716PQtEN7e26PTvx1/rPGFGRWkESym1xPsVU8XdeUFByDcXd0jmmk6cOzcdjs3FJau9ubk5d+OX9U 
 4/wON6kmyz33fGNR7krSacby6F15DZaHS4fSxEpRHwSppxhqkdtELvAf3S66flJ1GIqEUEiy0cUsow 
 tfiLFNN0qQkwYUDDitp9/R6Vbcs71gUf4lxbQtkpOBMoGg2Q+T8TBbrId20RUdX0xGMq/+Z1LQgnkl 
 zMAnZGuo4QetdYv3gAIetmds5Q6bsVvJ5gqnd8X8VYWZHkwva26NJcHPri9PUuT3sE4+Ke3tvt53CT 
 u6WbjvJxti+8fz5t3/03hy9E7zhm9PSpak+fg0AvTYHWdbh5BiA/3o76bgyHWlT2K64uy0PmOuq6MN 
 KoOVQpFKWJJ7mTXKbwdODxU2yuM34lcKxG9wiixvVR4fyUtX4zSGmpCKXGMpGVdNU65Yq3ZpKlIyqx 
 q8OMQ8V16IUVK7dL1kz2WMGAZazC6d2MSK+9b1kL05gZ+LfveQJfX8Sx4kTj9ykmaK45PG2yTDVwBD 
 lcez0J+cZ02yl1iN9rkfCbaNiY0wMB4JxEuCAe45nwDrCfyA0IXMJhGyW1+faqwq1GiBo3qKgNym0z 
 mQ5HrLqcIraC8ovzLan1p7dkdbe9ElTL9sMJHCqjYItK32Y04M+2vs7O+3nkaRiwY6uYV9Pr3dKvi9 
 CdoitMqa/0MSDrPUsYIzgeqLobJl4bCPdwvnp/FAvQlYcypKh6tDHM3/LCYSSabsEanW7lXa3qjb5r 
 69Pj2uGRJhgKiv3vE897eGyDRVyigXZdIAMPK5P43Cnlj2GZRcgMh77D5NhGHIJZbpgxi0zjstcBRe 
 HTWEPDHevaj8AcpP7JaPR+yy7rDidpMAYtZ/G6kIwzESYfCu17mG224wFPU8wAySiKAJ8AeJcil6Zl 
 8BKRm1R213CQVJE29Hz6CxfXKOCh84zjBvQ5LqFQvajCOemsrqiFIl+O22ARR/bgJbhW7Fot8ytqHj 
 XC78sUgVZ+CCPLLJA1qKkLDLf1vOk3UzaraTdTtq7SfuJzJ1Q7TBrM+Gr72Kd9v4hIjg8fcaP2zzzM 
 dprZ735k90efe3hCfaJ9M1ElYQomWUw64rFnTTgzkjpdaemhJiu+EUuJ4vMLreNRM20rtYzy9pP+bp 
 E9WJMsUkNrfytVtKD1LKAhjqcUcMcpt2Ef3w4Bo5MH4jAehmW2IwspSaM/QtWFMsfZCYNWmF9a6DSK 
 e2zri9icNBYhwEv7cBtfEpNxS+MviCwVUi1C8u3RH0FXZCTNg64wp3oVHKe7iZNcUASXZdhd0QFhjt 
 FmruUiHsHRKFFwhgwb2Spt3TSg1abWpfIbHKljylS2V6XhDWiQ7YoZkzSGCRCKrDB3mJKjnBJ4JlDQ 
 7YZjvEGGMGj2M72njSbgUVWr1vNR/WNaMj2k1gzg+SQHKKiqW8Oy1mjSwZayNVTomjN9CkM0wMjHkA 
 lk35U1yxBYJwqBzWgUKtp+86Vu+EcaVW9fK29PPm9lu41myDY/Xp8/L6WPsHvv5ycfDiupbvN5p3pb 
 GU/tNMqe/n91+MjmGoLmn55dHp6At+Bvql9CX1C9x9Pj37/+fj09B9YDh68PX5z8q6WPisNwRcxD6V 
 XGG3T0lFaSppOSZ8QsADTzpYd7crazb4yR5bi30Ryt5HGrJaqo227ldQIS9HxGoMe12wqWHNoZ2JlP 
 Kul5ntSI2pYS+mfu2pCbJm1AV1/c/TzyameI1N5rUgRm7qKYrzl+ihNieV0dVncltsYtQ+5IK3PFVi 
 5zFYXj6KtMvxdfRi0QaC6D52X7sw75aXk9GNr4vRIRb9fYQcqb81G286IJm85aX6ojCsF0ZIygy+Mv 
 cSLmk/HirvHA89n7omnD7P9ZEis1cSoCN6SmH0ZB413gwJIzNv4AJjyTJkCi85X9LpWtt0MxwWiOv/ 
 SwsAR58TmaITD0bkyWLK0riIuT/BuZqBjOoLwPToH/oe1f8IhaW9EWS9yW0dQiVbCGpblsScHFP/Qv 
 tPixue9lOgG+L6jUhbahNhHiLCWElbZmA2rgGuWyiRumB5ZoeB4AyEouQqavRY9a1vHYhC4sAqhPYi 
 LziiPZp5oql+igJ15sjaWcszS8Y3iFfD7lonHXGAw/Mx0b6VZVDHSkJlRE+lQjk0EqE2emJl84vSpA 
 WVzRc34RSZ9ptycTJd3qHtsmEHNRoPPS60jLvubAdNDETALikMwz2c52d6SwTBMeLRQAhRFlGDzIbT 
 SQcifYf4lEVBNlLjS0A74WSgLJZRwMMOdsHfmuhbdlcAJDKcEBDUwpfJ4//rl33577/Gh0mDX9Zqvg 
 j3wVVM7iIGk1SZdFZECMzBU4fDDA5SAmKaQLMSKTuMUS1si87PPWppDleSzpDy08UlUdVSBR6XS0jH 
 1wDR0SuHvKdNCJShjneikDqrogCps30viUDRUQi3rPb1uxHhFUTFUfrVijPb1hjM8IXmZHzWgevOWF 
 I/2uEcluoCW9vCNjvCk0YoP8UKiLTYX4S3fLHuHqmFafHTN4xpJAGw988BZHu2ILVS0S/qGKvEXzdQ 
 MwleHbpUCiW6CvgRdRN/ficM1zb96/Ys/u9BsSHYbs4rMKL7Y1FgryMhu8Bb4iKmlqrjIJ6xL89pjE 
 ySyns/F6wJNKOR8s22crObpeN/x4Yx6g/Zzsxp61jQKdM8gmSy2pv370UeUjsrAXHsk/r+Ed2Z1dP9 
 WkuIS1miOwt5o8jpFUqpTXvImTlSET6VvYgsSIeAXfQpZNZ1jONQpmlXJfbNystBpeGdjYIMo+pW4O 
 fBihfiEA1Ups5TS+NbXS9OzluvD/ALDJjR0tw6oV9wYhbgR1Kl2OFarpWSpYqi08IZANO27UCRvKSx 
 gK9+v0ro10SuMmOhNlJ5hWls50SRE7RUlEI7XzEWIMc5GRrHlszsWYL4VHuaWM3YUxY673vrWOeaYL 
 ZsoE5qtquAm0VoXSsuWYp1R0OoYKHz/sCIKinOxYYXFso0sCORcI3a0+/pEkEhMh46QwWPwBEYQ4M1 
 LkeKR2KQNkNq1iP71LrEEFfppn/4pZRFP+ACXH1slYwYRq9JOHbioeJNr4O6dJ7Tw/Ds8d3GJtmVta 
 54msArfUGTheBrSlBv+BW8npUUgjJ9GzO4GrA00IsiNVYW8rhshHMUzZeUljQTBeoCqgpJ8r5UIB/J 
 Aq5mzr3cHZaFS+Z6qC7Fy9AcbBKLYYchSMBCt67EigqBgyk8d9V7guqOFWVSkbMdRD3W39WNWDjELW 
 ftwXDO35iGDC/d4Y1dfDC1rMnl67QbCdFgCDYMvozayzNS1VVTdUDSXUhupUiPIIrh6hNJpW9EVcH9 
 /VkPtyoY4TuqjJ6n8u/0k1DaITKqBToeufJP6Pv19Cn+7Saf+jH49l7/78PcZ/MU3T+jXPv19is9Ub 
 NZSPz4adyrQhasDvSKGM3Uk8dByyN03SVeJoT7yJQmGtilzZqkZjXnIqFrny5o93NOl3uO7EM5IYyp 
 gIWo047D60peEs/uBqbIdCwmyDqvMZrGV2Fs1yoNDnXp/caExpruq4RLsulm5Oft1WbuglS/djDMhO 
 AMOhyNChonm4ZCeleBpACf0QBSG5SEWs/71xEw5Tiv1vlSyVxU0yFELEXVpVjelxe9yO1VyukaF7cw 
 nea7eI6Bptqwnq6or3se31tBnntyPsmrXOwB9bE19UR1Iih0AQdndCIdI/Fp3ewxMeN0uxovLpSx00 
 HlO+MLRChtrXTiGTqcGPlS1FQfu5jVBHLTUF3pGOuHnVigP8YvMaTkckECx9L66XEOYQWvGEYeqKyV 
 3ZvPmOqpF/xJZPJb0U99GNhFhNfUNYC1tmk1prQIBTNeSYVq2kE2YL089s9e7HU53QwPvNMvRKnH8L 
 v7ik9IWKbM9Ciju/ZRSjStxNjGq6zQc/qpjp6lxk+hZQs+dH1K0IqLGwHBeSAAT9UAwMrODFdtBigM 
 2PL7tT/AC/dDcmmsdBkfxTNt0PcChLFyDuLA1jMFzRaSzsHG7fTujw8XEPsRsvlE16KsuNoJlVXgO3 
 ZfOjRKvoKpBS2tAM1U5FDq57HphNcmm/O3WzylfUrLzrDKaR68iccLHOr8c0Mrc5srHG4pSMl10uUE 
 nYNg0yrKfrDHZI4kVV8qXVWxo1PXeTnSkY4GLwYOECfvJOF6Jhyq259h/FqRp07E45nkxWObR5RK1Z 
 2eFqoJu84Bdr3+hcFQffj16dfK7Dk9VCsy2YdxoDBbuy7oBtw6Vlcq5C/VjsiplQdUY7d63to7ev3/ 
 zj97H1/Dql4yNPLd6x//1/vj09VsQ/EX+z8KeFAqR6GbUYoJQc8eeSW65eU539rB3GIFVnJdSwT/Jt 
 0md5qX5bBKzEdbEBo7oxMIqjhdZa28vNcxDe492FTCGyIeVQ+KWpOAVXlVBwPzJ7lPOHpbL7PAceGD 
 KLbAq/nInNTS4KzXQIz7rEHczjQ3N1R6GOuoThVtmA36yokqMBRfnidFRoMyaoEXJC61ODMjHVIfGY 
 NtQ0pOMn/uimmXNomI/lzmawXJeTEWQNhe1F3hRwa988q5vwqVTLgW8eSn0prpoNiGwAvGa3IIMNNd 
 SzTL3id078xY0rGxoAk37A0ycB113At5bfz7yVJBWQbbA/nn1A4qhzUjHN1pzyOhD1hyMtlWE70+hR 
 3YPG5Iin/I8RMrz8D9HeR4y5XkYpDwPmfI8TDsPkfI87CYPifI8RMrzkGH+cAPK0/v7buveHrHm/sx 
 2iV3ljAqdfK8LLQeozMLEuXrh1fw2WfT7TXm7YiwNHum3IcB9YPjvPJF+spxoD+TadNBfLMY5OyicY 
 /gwjBai/H2T6O10ihbiEjSt1YzRjVflWMVrULYPKZbA2Y0WS44tJmoGCsOFzkajS2CIZK0jDBAyRxd 
 4jOBiOZwCJBxawY9eHr3P9uQ7M3UZ+4jCb54W/lZnLTyc5NeSh8l1RuGrCr6aMPoSDJKpApfRD9Fm9 
 M6Wt7UUEdUVVmsYyhHjCPA9hioNrCVluMHlwAzFcutxORp/7nHANmzcbclYpXA6HTjrhj3l52HF8EQ 
 jFjU47GZYbkpVxtfiJ4vBP4mbpDGISC3NWC8879CmA0oKz4LxCua2STvrFQb92UoXm6oMLmXXGopBK 
 9ZtIa+aA5QPM5X5VXzwDizB2rxzpO0tJx9vxtl4jfT8yFHnBC4wOg4udL27i7Di9RP5sFu2b8ZsCU2 
 B2fJN6ctUcF5bFSV4SRe1uqBRbCbcQVy227QUgPrHgTYiVWHDrZd+E2EEtPV7ZhiNylYckBmLGlIRK 
 8BN/MKye7qupZTuFzcUrDiZTAXcQ+3Tvb6JzQnTI7I6wUUpKaPc0rznlK+THhTdpMVhoykiAF2+qex 
 6VdSayFYuKaM46rSuI5pnVUtTH62iYlQrvTbWoBj9tOVlgPGW3JAN3/zYXyFl6GapzOzL0lURYamAc 
 nLpcMlq9W3yqG4XcVW3Mga8QxbCRulmgD2dXhsbwyy8/w6mg8FyRqF/sc6Wq7BVUZBMojAZcielDJM 
 mYZi19tosOLMIkCyQVuoeYn3rveQps4L7ioenY3xcifUHiGUZoZizAXC4jukux/9EH0HL+I4x1LxSV 
 nYWSIPb4t+9vbwdhP/6m4zokkVhK+2OvPi+0rR9JAO2U2m1u4IHpirkNmYBikwOcaSxf52NawGCBVt 
 c4Q+lONVmp+wV4t1KaxWpmSRVpsxIdsviqNbyNPsYO2melYMSPH7c9mXeuk4mzZlpvOPiRea8d7bXC 
 1e9GVplUhvUeTzAdvEXRpfb4KvKlpTqWe80pm/opq/9J2WLC0yVl00paLQiQyi2U43yKdnQU3MpSqN 
 6ypX0eTVl3l7XoDB/vjJZLd9qLBNTKUGy4EZcPbwXTWXBZkFdUdIXzW8mEdrqE4j9x99Oj8NEQlESR 
 Z3IbNUnWYqae6vsrHCIDvgnm849LUduyjBg5iPFv2LapMyr7uINVoJ0TrwO5mGruwJdwzB1FkAaoSW 
 IUwUAjwypAOSa31UP1G2ROtea3UR9VXdFkhPOPoD9nHC8ND2ljZz6udkUoTLqxWnJa06OcQwPkq0MH 
 XLArnlZhcOe8ZAtMnG5Mw53zTt9wqs4Zw5VdGNMsGX0hIqW7mbvc/hRikQaErutFR0s01Hvu0bfhpb 
 D5NxpW3YiZXMyEViMw3qKZxKR9kT21h1ofsj0sL4plhRpnSgoDMafLseFef3yuPfy9PjorXrw4e3Jy 
 cdfXx/zb4kTI3WpNX3hX2+39lXasbZyYAbs4VIKg8qyziFIofp8KJHxrapTpEz0tImo35pPJoJtsnO 
 XqWkB3tyu2hsGSF+r1JJTgi1uUWFNC8KxwfUyKBpT+8fR6bveh48nGItA8XBYYKtMQTA9pU6nUHv7+ 
 s3fiEl6kfmvfj85eeN64ahGBJMJVYA32HMeyikDQyvdC/gzO9AcjuPJatPT1qE+8A5lsuY3rHqjjAx 
 pWeseOOO1J9B2+DAPyrFflayehmWKxMjGqfp2JwbrH/LxWLJVm2CrKjD7WDv45UPbgQFD84MQcoORT 
 EFkJqf0Yjxd7HgmMg43a1+RcBpi745dkoU7HpBWJr7pAhZJhepw86Jw5o9NiLxrGkBoZucfpRAEqNw 
 ITSCx9CY6j7FB1YYzQjdXEjVcNu7UnuU84GBaP32jZWZBuBOaibkoU0gb8pgw+Nfuuii+bXxfKxg+B 
 yAN9pUNyCclW4Pqhs2NlJ+UJOMvW+WkH/dV439/7k5tqK71vKH0muvM1MsW6naLku6qpCf2rPW1Inr 
 d7YK5LSopS8N2blqlHaubOa3F3hmM8/68Tk5r5qFk17QHZZT7RneBZk18Iht6aOm1E4vuVWmatZ5Za 
 5kDVloBjVGFmnmFktlVi8fOPZmeOZ7OeC/Rq22TzZYsMn3fqiwseZZ6JsIA8SvVx33IMidwhaJ72tJ 
 RUfefmmCndGXy6nK0mI9G0S/j5b+G06taEX28nkYvpyO0h8EoOR8u8nymUqLgDQxdpagAIxwe3xwLW 
 ugUB1y20DEeZ2KVI9bKKsfMVu90d7/34ejNsXeXgo/fHX18/ffj3pvjo1fZSxVjtIDjqQeoN3TKfPj 
 t/fvT4w8fTDkQj8a3PQyKjCkCEFCmK/8eZg4vJMgTtqwDpKropSZbdUL2RwnZ16H/O3ZgTHloe7efP 
 VNb/UW2/3y/7Dvlze2+3VmDVtOrO7sWi8ugQjAKFObgBEuxu5awWVBzmJ/hBkDzI0qViuP4elcZCGV 
 Feq8V55Zl5+ClpMK4NHy1YJ3s6miKExgwJ/4S1qnEA6qyjUzact5CdRNKJAs01lC1tsrYl/lIs1WNe 
 QTV0QB258V0WHcWzl5MIX/W1dWqCysrbqJsMI5fj+uSDzCzCOX5QPs53npk5PYZtzQ+p9jyHG9NXIa 
 csGuAxCLfIAaX745XehmVb9G6Oj5qtnl01Fz8//afPyEs3QZkftr79eT09X+fvKs0lWvHSZ1VHk/bG 
 ET1aVvdJiDXNRnytAJT2txUO3m0wkybx14RuQPXi1JPqbRWlP5gwkw2WUwWnEMDWerLMzi+ORoGiiP 
 RMJ9hFAkaeLFjOw2S9XX8gkNjDEpKnIFocFiNAbzF6W8vUYu15YlLKmRIfcTWhgOltGHBPhm4Fw3aZ 
 JduGtxQJPGaiHVBdt+JF23pdSqIC9tjsOYl+4rZ/1bw+y2t02G+Q7hk22RK7JqlRcXKDFS7A1aRiO2 
 9tFyCOivK45UtAV+xJPZHob0+/vVBzxeQ04JhThW2ws4Wa0dBNDxTXREBIyoPvRX5AqhPHxhon9xv+ 
 SkQVe5Dh6Krl3WJ6OSEpaANoUoIKPBROVMiZTc8bJeN7MzVWEjQKqdFFOJlWBFUouV4eiA2cOrDUid 
 MdiW7bsd1ioBDgRwsjTkhEaJWAgsGxMWT35YY7D/jaM5SsVtS8mYdLreSvNhFQuTFC/fq4YB3aYNws 
 lCYlL5hi0LVlrVfpC3HtNA0SHvNHqwTsbLcx2bCekWDa6V3GpenBbqkQIR4jGisEKldxtIgpKfO1KJ 
 pc+vKxJvcbFmQtnFJBwbQzXKtOD6wLmj4WckRxMZiD46YRBTh94VdfpIvHEPUdOx6Gyxu3WEyQKvTe 
 5ZUEjD8ch/lqSMYM4alRVaw8te7OFi6Q+tFdWxob39xPRc8rh1IGEtnLCsasw8/B+nKijwLYz7giVT 
 31CaUzTQZeYlVQwRCZ7itqoGp8yEwr6yZlAatnrH9XdZ0RXtPnLpX/mOKbGEVsTUXwJ7UnZc0w8/JF 
 cztivAEvgMUnCXo1Gtn0/58+GH0rxwjTAFrViPu5X0+f4UxPtoYY5kspF72QcyUQFRUDjbpW0LVE9L 
 CQo2PUJNa8W/Y1dw9JtpTaZQ2cbVNP3C/m1nWrsozG8Q+bXhaQgJGGKsMboXW1iqE8Rfb17SsTWnrN 
 kuqgglln0WxnRNDNYBhyDkrmwSOGfPRKqkb85sZJUeWXDo73EuURZ/G07P+GFgZkhwf0uOHMekjJLn 
 iAJb8bDTGy3plzJlG4+VgBF9azw+iv47zG0ZC7KhAlZHWUGD4U+Dv4P8dz0iU46icLyesYbCTya1IJ 
 bdjZWvcKIsb5Rp8jBkc8/njzVK4bY0uEVZAgRcXWyTLcEYCXL2jt5RMREXGhG9n/SKHL+0nSVR73YR 
 vsC+amPUCX+/Rt7N8PL3u4VThUa34ModzUj1lN2JMi7HzDB5SqiVddDz9VNMPrZLtO3iqInKaMeyGx 
 /CkPIYL4GLzwCBaO83SINR4S6N4iqNQsUDNKPaboVG0m5uPormzt/ko9nEUdhRSM5JWOziU1n0W5Wl 
 5UTCt2DwwlhaPRQKg2qgRHMZuYBiy4KVRtAPwCIxgl0dw/Msvdv8V3e+2v2tBVuImXWrYKxFGila7v 
 flK7N97JejC0V6IZgU+PPnzF4LAYElZNjCaG+8QM8NNVqQKHFD47o4pGaVn6f31zcnJKSba4Ye/vn7 
 3y3Hvl6PX7+DZs52mUnU9Rb/IWV7HDpLoJok+2szUDRQmDh1pxo1W3WDhKMuihzych6k63m5KJYov8 
 NY6AG+iR8FS8wWVU8kfgCzv4MN6qNPpJ27TLgwP60DZou0oXKPVxDpejVazug7tk4eGifgpepXDuUn 
 qFkqvyHPHOh8p67dkC8QblemkodJo7/gC8Ucs8TE6zKKmr2K1QEjGigD8m+hx9NHX3SxhxP6iPjLrt 
 IwaSOTj6NGjqL3lNG1WXRy4SPZnbt8YCiWopexfFjYmPHz48K/jKWXUjnws24GXbAIPI65zXZxl+Vy 
 NWc5gjQwmfsmiWechfnvID183+dHrpjz4yL8/Puxakb94mNEhFLdMcKQxvbkeGvm8fzmz3/KuedgFq 
 NEoHjs7AfYA/GdYVM6YmnHRbWrrkVcBht2w4Se1yV7aH6DZ0KEB2tv6mwbYCA7QAK0Bg9W19X64qfu 
 LmhBPPkdnHbbwQNHbohqjS5CIMXae422vkeX4coa8JOVqGIBwP0Ve6zNws8A1LifzfNz3rBbG/dspJ 
 qgcY8rI/nj0OddoRc4eML9QDCn2a72eJBH6cYyhFL3oBG+Lu4m8bTXC77Vn5PUkHAIKE2dQR+siRAl 
 kYUOK9nQBXDFOguwQ4N+mMR7HdGcg0/9rNKt3FnYCJxpGKH9TNxxEyK0t4wzWt6N393HX9u2IsIlKe 
 qIs0mLPhA2GzAZsnOyCXJ2sZBHULKZwq5+5zZ6tbvZsfbN4s9fHVbDf0h3fmf/UJa8M9+0sankqGF4 
 YeIGAgL9n7s7g14+lPsVIxC8v4BTlYeISWxvjy3K6yHsqsKQb7Y/usxJWuJutcprD3lyy+FZwwNB+V 
 ACAxoLTZzgIzhk7mXJcBExuTiaJc66s9wopeTNtwbRl24TjYa7v7yLvAi/ylLlR003toBtRmmQxGSs 
 T+cpNYIiQt5eNWaYugkGQ9FEhRwoIZZ9TwpD6VSx6jugqPAgVJMdYcH7GYw0AKcnmyr2LTwH1BRwWK 
 h5LkXYAGOTiwaU8r3J61vncVToB6k4IrRCnYBi8ldSIQqvJqrIGP6TrF0HRxB6xxSWVsEH2lXaskrs 
 slHVJnBDDTbFXSsWqkzlsMdG70wiiLW/YMSuLjB6ZUGsR8KtAnIo3JFEVVyxONrxIW9GGStfrBnaWw 
 105ex5ue10UiUmQuIoVZlVT2ngXGuPvsY47K0qWc4RFEQ2nHIIedi40h/oUxg4yDYyOMak0O6pQDmQ 
 gBYN8AiftNJHWONm7pEDH7Nij4TCf6A16EF0BkCif9GiWR7QAmJp8nlMKMNLfLOaUL5rZMNwTTBnaI 
 HDgEj5L9MLKHCawXrzEa7nH7X8q/pGX+p/mwkYNMVZpkNAsZdNmaaCbNy60BwbeoH5sGi1xDFiV6JJ 
 o57IfiOrf8JJemh6pjNUqbeEZmQzNiwMcwmcKGAyA5uA2cl9MXWjqzOY4WUU63ygcwMgK3QFVy8E7/ 
 HhE2stuvtB8BkfD4GeHkRWHIy2F2ig6VAwD+VLyzIA1CLdTOktL13mYHSDj0l5cDnzjjMPYoBQdeEm 
 9Z+Hesa7TN11oqkNPhp9iI77Fi3cxTfXuaMfiW/oZp6H4G6ZJnA8pWbl4ElnBkKfpBiyAOv4TIgDzI 
 qdsAI5TLq1bbmIdy9rDYlTnOKITkHJvo68t9m+CdUiUDhdokk8w4/NUYaDc8suiBGNPsRFb6+mTFHM 
 5kCv/TCmRi4sGUJbZdFJQHqwzvFkvZpgQAdOxjfMpPLyawv8JtGIUyG9HqGaHH0v05IquWq6lG4ZpF 
 yLHlNK4tGz1Tvf28Db0Z/Htx59iUkYTo1H0hI3Lmgn/Pp8u5wSWHurQzXNzjyPEAlpj622yG0lVQkI 
 rkrLtn15tHFQsMmuk4TDKIeNU1YptmWq3pAMSq2hzGKGAky9xAIIaTYycWhgIw1pKEabu3MDDGCBSg 
 04zMN8IPGKscRAS6fJ8PO0LUBTPM+rqJFHiq0IMDU8naTUEOhZ4TN5i/wTGdzzNLpoVsN9ZQEqNX2Q 
 7zy2NAYhXGbWJscutDtDLgBBN3rbcty03PNH1RDzdqIp8xwDo8KZBz+JDspl4stNMdppPHlnDLcdwZ 
 CeQjl6srr0uUk+tSC0QjdCqadKMFAt9r4mLTRfgvD70l9dPLZzKQr+w9gAZkLpxHFYGcKjcIrZEsbu 
 r/Hb298RM0543j0NxUKJOw7vPhkqzd4bnMSUdvsSY+ZR3OMco2ZyYRiWhmc3z/HJmcjuqO32PltLNq 
 pMeVEWcWhWb0BolG/esDPbt2fwEbDuVPiMzphBk5rKrXzLOpRYWeSYcwDI8WpGizrGm0HZFyUQUDkr 
 mARJIZ8rRq6P3aLIKJwXhEz38v387+aifKKPmZ6lr1KyvD0F6/lUyYLybDhBeIKIbAk+3hkrYBeHwP 
 O/jFV2BiafV0aIcFVmjhEELdYjBwJGAmiy6hYUhahtmePbm6B8YjzKLvoqqXBkwWo94p1kP6FBV52T 
 waAUKCGw1YJlLFWGQPFmLMq6NYVWdEUBII+04lAUrXSKSytt04ywBDdgg2TiuP+qtlZ99KKi/167Ce 
 5Ix+YCK4ISKaiiB9D/jvYVzDiEr1gwxNYp+fS/87UgbNH7iTyUChYMS1tDbEmAGSa84hriMgebVg3Y 
 c7jbiAwshGQHZC8cAYeDw2Nwn2xElo12lgkXVFBxzopzyzxcguryGagS2d6TuBprYL5sVVcFnN1xSu 
 FF/ZWxGdKXNhm7BW0e7AQVef1SZWKVZi2afLVsrp5TtWe9Lh6/H/phDWPji52mERRrKJUotzAGerH2 
 Ko0GCAxL4sDipjyl0X7AW6/l+WrUEe1sOT2+RwBXURRyJnAPe9z2yABg7EOcjQGMzYAxa6hiHwPlty 
 DAIx7aZBG65/VXhyD3wxCLtipQAyesvFvO6BSsgTNokhzWAcVVt0++KIhp3NrEBUstmGQCRPU/0adm 
 fD1OgZnO2PB+MCrKmgUW5jUZDNFkfoCJpyh4+HNy3GMCum1i2QNDum+OjDyXfHnlq3HD0o+PT05PTD 
 xSW71sDL7LhUeQ1WaaSEvvHG+M6g7lV1MPp0E3YhkaozWpEHWgr1f29hDQUIZ1t9fHbNWHeN0XiGTC 
 LPixWxe2rCjQvma3dqH4OPKq2gAP3xN4F1iZw2kB/aMyn7tjRlZfZcw0t2705jfL7zLVXq9HDWkwhC 
 G0GUwUaxDtywPwP09E4OoWGL89QXXIKtNZnM//e3t3VaouEzOgmA0zcPbppFORi9+EY1XikWr0lprL 
 gmNYUNXB3RSRmeOmGGNx19BDUeo9DRmt3RjQftZ7DxPQTJytvJjH7+JVE3DCJG9xKJsGCfu6lWHabG 
 4i1p/2a32gvz0CT5zlwX2fL28oxTsfGo9OqNV/AuMdsxqgfs7sn1aEDwW3LBLbWb/kFBwfnoZhhxCY 
 K4W5P5T8i2VUyRaROViKzpR1JdaO4IU7mIRUp6UHWahK7DCx1dS4hKPa19g7vV95RmJ3fa3fKD4oDg 
 CtRb1Vskx3a8HU7kkN82I5I5sVhdvjypnvYbjedp3Rr1H2x9yTYJ0rBgahhIA6/OXn5t+NXtbUZtJ6 
 ZfGnl2di5IokdYzlYooc0YyWIj/znWk3kN+OEbgz0fM65r8wIW+1k186kp0OZcEIMcSWEKnX+mmB67 
 TTkomFFy5YANRQjG+fgOGxI2BodUMnW3wfcNUpT8LodaBcjFUxFgoKxq5lJzGC5otghQbQHSqfvOr9 
 0t/u2q0vFaOQBif/WbrNytQRztKxSGdnZ5w4ugIGmX3+RVHQwbXz2ot5ekYxCApqxrGp8Z50s6HFGu 
 c2CKdCqc53rrEuwudts4rVYQWHiQPvK3WYVhm2VEEvwikKwGyyVtjoIku1W2t0Il6yxrKV9Gzj7sSM 
 rJ6snBdQZkG+8lwoO23IEVLzbjM8A1FtRjJsS2pXmG29Vp3uzh/MgU62H1nkyWoz646x6sbdMsJF6p 
 2P2dDcJbuVkv9tluzRqmLEQxr/d8Vy11GX9PjZEoDFfnPNE4LSN32kc8QsTyT+9nwNnIF7LaDJAK5J 
 P2f72/iMZNV8FE5uQPW02m+o5lKiv0CXqoyTebol2hRvZJpRgXD8fndUnvJoTQ4Jl/XC9JJVtNwk8c 
 xZ2ux1b/u6h0Cyyi6dl10I8fTwiHQBluaRaPo/6Cwy3M+00d6Bmrp+sBh3eRVpw00n1yrHOvqXrryq 
 G2ZNmM+G4ZuioICYe6W6zeccjqOz8AyVVDrUsjhGtprY7SdtNbXoCPTrWJynaQiuL+WdOt0jKKcYGW 
 h7puBrbaoYvoKYb4WPXePCEeVfSxhwEqTsjl1ziHMq86gCIZmn3osl2vLpnj6Wu6tcPHdXTSTQDkXI 
 pWBQ5NtVSRcG2W0lNxoYBpOjL3VbVqBypAcfUPggVKzHvWHTfGNhSL2kQ4K4AYzvtVUfvPaiIHWQFN 
 ApEEOLj1eQmk2xkkpPvHlx8MCx45U3tbFpkoax+1Dum78Po4RVRwyVup+jiYJsXWb2+l6Bj3RP6u0f 
 5KjGfZWxSSJNDLJW2MyvPnMzKMz+t8oxyKs+knW/KOs3RA8nMznEvV1HcXAdyK+eyXB7pPWxC2AnLh 
 trAeruttPrI0mVZ+zlvrvZurHNc3z+XNfWFcScxb7P6IeRETPDp6IFTwI7nHRBnrBCMgbelcMRMTkX 
 WSUiWUKio4KBcAFQwP52j2ogwrJN2otF7Re4DEjcScELGnTyGxOtEh9iTVbtYTj7Nb/9ESJ2bjPQrY 
 cQdl0EkvNEqEOki3wIiqYwg4iGUIaRYGRUgpfisYxCQYSLNxJqTG3GeH1aH3FYpF7X1pcogOhrrWzY 
 r1/3Pv71+86qnQtx6p/S9wuT+Tue4afnV61++qz01Jr2G5QCm5einpZ1gDagq1PDGQyvt0qBVBcdQN 
 Xiq4vH5CGiN7K8IOjfKAw3KNAcUyDRo1QS+6DhUk2vZRrF2LR13vaqild1NhyRw+z158+b45ceeRbq 
 7rk85lUwJu3VUBOvUuHHOi9tYnbc7lF2rzr/UU5Up0pjpULsW55T0vKJ02lGp+CC8e6UL3L92XlF1z 
 qR/xkkhbSg9umE49kSpWFJhmOgCVoBXnZKVjOI9bgLOwRetvYCMIXGPVwnXdoQuNFtaKf6VNVHhvG2 
 JK72WM5QRx+9kd1ORR0h1xDskdtLGsQ3pN2gYKvgyOZckFp9c0/zZiXtNxgZB7s2y7CoM9rLfBrZXp 
 mmHhcWl+P1y3lRIoQKC7dWspke7dG2GI0vh/wY2SNP+TfiBSnbgnnoLuoXof8oznlxDINSwwr26gJD 
 N2jxUNQ+z/ZJykK4QeKQY5UEVfRGKtEbWJ9lG+pAtnWEWqhy2KFO7I4CijKl7e8SGLagMoAEGhGI9M 
 BSKy0O7l/xlIs4EFVSqq27syrAWqLrZJkCslFNDNzcoSzoVvy+qrBWSdXfD++TVgWhdm8bAxa+jwvb 
 i0u7acWk3MbRyItP2grZW2VfrpaSZpiwDaAOs6BilEqPE1PRN5RP7Km49TUfKS5t3d57WQ4LfKssY6 
 tjP4iPDM6l8QsFrHItdusIIRrB5EI5gU//3RK8Jasdh9ADGw1Z7xblWNggQCNkHWyCptxeCm7bSA7q 
 RsJ/ggwP/QMq+3tnPnAfe3mx6x5zKNuqdc6FDzs5lKqj/gBa2QTTMSjEfPpcCCeexD8BVk6Nd1AsBX 
 jW1sZF9zcxoVAr1rpOuXdzhXJbfSaW2/gAVhUbD9GX5ITr2siFzPRVwmx0WtzPu3E/5XaKB7hV5TU0 
 EGS2EDytLaqF785rbiZN4ji0mlEIxMc6zJvucde1JdhBo5VwzuS2Cbs/EWuIW1snFlFKyKxfLK1QaL 
 7L9UlxA7jqoYwyYHbiW7iQQle+ADvXYWIfa3W6llUrS6raLvBwKfmTuLdpx6u/MTqnjUTfDDG5Ptkf 
 By/HuBsjh2XiQMreUdbi0GKlObaCus9gN4KBambuwM8lZUcmd69yKkOSrbN3j9deq9+RjPGFgXRo4E 
 QaqU8E57aGtYKVhVeDCsdWg63WprZJe+wT6z5A3fEW4vRaWQvzAk0syW3oujU0VUmbZzD4oEqs0Col 
 FCFPxp1pBTMXbem36ID1SkM71d5VASNkCetK4nrUkorBMUjfNV+G5VK7VeVv8FtoNL8cSLVPfhRlJ2 
 Oew+RJxVURMY2YYPEYSlZvRi7Da0ENxY61Sc9rqwx9OfGhpELyoM1WigRWMkhon/7bASBvZoBQ2M0R 
 tfCOv1Seeb/TF6UdVP55o0Dvd2+/RcdM7+sU2bqXHR69OfleGexgRZYgRYPI5BVLgMsb4lfRAXhnSB 
 TG3arRAJaY+EP5ahS4NkTytBtaB6P2x2t1apobfk/p8dWzMRssLjqkjJ5BllLWk7rH6uWuZ02pLXnd 
 FvseUVy+QwiQ0zgQg24anuoxMKFTOBHHc0Mw2aEhrevKNaC1Js8qCtlTZBmQcQO2yvaxuYq2tLHojP 
 GunaOUK26whrGZ0fZH3F49ReUL3L7PlQoWrP4BzcfSJ4ouQIxdjCGyRJ63e63fvf/vo247r55blq3l 
 om5Trh0iHfj85/RsQIuBnrBcvT0/eQwvKuKDeTvaS/dhYGMCD3WQv1mkioCINvqdi7NN+4RwN6vJ8c 
 4OzdfpKfTXM7vduOui4u82PZxIr3DDT6vZY3+d3uwdyYNvcwW2i8suZkO6uValrq3iTqGRzpjy2EPY 
 nDd+hSMY6JxCGjuniLktZptNynVyDYPXuAbG/CaoEMMV35jdjRXRxs3XBUjS4IcREbSZxiC2V3ZAEf 
 ipF8lfuPaWTqnY2mi8uammgtYSvXdQ75w4mHE4JRCEoyxWUVlPuX7AmfKOWkXAmtWsMMpEP7dLySCn 
 GyHxSlWTyIntS+WqL7QeDUVLOEzRrAE5gyvqzu41sCw4wxayVovin6B0ZGaoIDayUyZHrZSc2jkKSI 
 58NpdTBFw3GUwpBK/Rhx9yFukHY6Vr1aaudoInk9l78qL1npxyozjVBJgILkA/3JJgSPe8e9Dly+8K 
 NAM/8rpf5wDdg9ZNDBAO364TMcYUL9iCM8jfKox3vx4Tnlf2cqYsy7O/mthThWF0f+9Fj6HFHY0JX3 
 wWH0o1JToHfgdqeshK+vkD6lUCHdh7mcFoxfEOZPk2lcNZcBgKXIntZZ6gK07ux81hk38OMqjXUY96 
 Q+FgeSKotpzXDdy7iFfPWKqQS1LJS2HZlG/32BKoEQqTfJMPbjF52sGj3wCxp1mHmG7H6eWKeQ7Ht4 
 U0cJxWvW/D6No5dpK0wyy1hXdnetzxolad0lqIYwpj4BRPLcyoLMpWdFtYhxITirtQQlFIAp4Or0gR 
 JEjTOugm/lmvgWRx7uR7qi+0WXnkiA0nnZAdok3vbKhukdICjKksulhO80rnqjy17e711Ansk0mYZ1 
 svDTBpRrHbTMuhFuMnrw4XBSdMyLgJqfxmL6Wja5hSS9OCFqsFHgxWyysPnWMe4xHNZd8RHUHcbx8H 
 Ej7vxm2UzxDWtW9EbGRtpjokqi2dGt6GGYKI3asDP+osL4ppcm7oN2KXJ9Jp+bO/htsnoHDqY55ewk 
 qiJJE2B1ktgN1lHJ+4c5YVh8ywTUvEE5/hAui0t0mIr8aHlYTqdBdOE3NwmxlJHN1PWrtA5ypiQwXS 
 2bRuIW99u7gaDgMQHiKnZBpjrOvfh3SCpolvJqqtDvWzES3XjRrt0hmB/fH8iKAydwVm73d5NBRrap 
 AOLPqK2HyuEb+A0gVUxr5KGGjVATX3F1+U8LtK+l/8C7Tt6fmWaq5TXp6NZCRRT7PMRF1YPm0CfELg 
 TFyCJd6AAl2MQygce68cJTWVk2y3C1Jtbe+dg14lppbRBJC1jlTHIPR1ZqqOiBMSPwHWSf420Mu+X1 
 Hfum/gQojt5685JiaI4bvhfJfQG8SRRNwvEnXJmx8w2opBLfWXFzKkfrWvKKmO4rXsmxq5ku18wfU5 
 LUifqJ2UFWX9OmeBGAz/XiFb5V7Zg1dMKB1Xbm7giRS681V2MRXtW3NjEAY4X2W8627lMmJYFr0ReZ 
 NRC+cZCGB1s+WAD4JH3RTnc0GrI0T2LDzJz96kHY2m8L1CkGK7Q/ocBs16XLuFHVxvTHKy3/R5cksU 
 iW40F5AYcEbC40/6wnFW6UlUt0/ZsXg6+kHaYW9QposuKYVtlXU6QpMxQOCYWdtfrD/8J+IqJu6cFX 
 oKHhQWZqTJWsjv50j1w5ylXTFWIwMWs7EBVQseXQ3+21djFmdLdazy/duNL2ZBSG3y6YCsDgRkRbhI 
 PitByivFvgsdOQgdTZlfAQGJraeD3KGweZPiv+8ZWekABGpVbYi05DY5NOTGqyRHdauK1U0BQtrHIs 
 9QktY2I6XoNapXwwBYyp2TqkV3DPGDDB6ExbkTdy04t1dmwPYpVJhUZjNs3U5fCtkOrEtqBN2wnu7F 
 yLW21SfI4zNrPvtGV9OC7HCzv44C6xv2UpuTnVgxNivz8gJ3v/R1nVTKXQjV6UmFKhe+6ouk6UtmNL 
 /u3CHh0NqD0x33OsyrZKCmN4wGlX8VY2nx9drksFiIz+IlYxX0cPcdbz7SL+izsKTwLeh4Tz2Vkc5l 
 wXG3RO/MYiHLdcsy6stdthZ1xqN/pNSUEhJLiJp8YNzTr0tQeQmoHFMUgW1hbBq7OY3MDYuLX5cP/k 
 ytUmL9Skf/N7EuxZdd74AwwdDMfnJvSulfdHHhpb80dAhEUFDMPKPJ770vWlG+DabGAH3D6SIa4FWL 
 t5rauB8r+pViTmrFiYa3UjG0v0WrZ5FuswXWk6t847vRgoRTDsl3Y0nsnei853UhhzCCLMBk2R7vCL 
 PDLmYpTbbKOD5Zz2pKMMzXqgMI04s3uYz3fRHV6tsRc69ECCSQtlYTE8nOQVjNBrpfwxhmxq7JZ2s1 
 3U38YJoWkv1hx2WYp0Ie7LOGutjO/bZYBMRG5CIJuVIDugRwMvCg+Mg3IfsHkrG3r6AkmNITV+Eode 
 6mcp20PpMb1beHtSUsUvelsOZNJuzNpaKBYdhzmQiJ82WhLXyj184ZdpQwD/lvrnZwsnoe7KpdtFWn 
 dbm+PXkgUmIApt0b4baEo21+2abovnj/xE4ySxXk5OLqD755Gyc6h4AC2Id01vjSoO9sYBShZ/ct2n 
 Z6TWJ5lKoRgHCvz9Ha8bVz6EYsCDvvx9si0S3NmL8NHrAGriPO+YgpsVamJrPyeoH7Mi15K7038Umv 
 NaByHrZ0nj3Cm20+aZXt8Q9K36Q86hnuLQQeB4ja/MouZEjYZmSP9kiixSOIsx+rcAMHHOjjQnKVYO 
 EJtxUxSf+7ZxLsMvkU1HB/Ki4tUXUQh70s8sWsFqsTUIq10V7f80UPn6/YoJcmbM5ErIdxcyVHrsTK 
 YWKUdsFlu2mxUs5pd16ahdkUFXsLd1Z2qE79HRhBY2cBWuW4crK/NxhNedTnwJWvHKk3GgZYatLkYG 
 x9WHgSJM8duF2OLcOAQY6lIsOseeLLGd9kLfa9DhPg/+HYiJSeIjRwhfB8Iy8HC7yAQFf3OixrpLbF 
 SggZwM8MDM6AO088tPZd+VkJUFdLMVUj52hFd39du6BchgTUwQlvbWd11Wbepm/J+uhun/Jh3RNaMt 
 0qxbLVryIHOi+zZE60zDvuz8iH/x3Mghy4SgpbU8dZazDSxGj3olWzNAmFIVpnXVRA7y7jOHxHxO04 
 p37SO+r+HaV3ZzM3rc2NjN5GwOBQqp8oCdtiIHCyTCmy0+Ut/uZhewrIMomFOmRvF6u13gPCvJ7+Vo 
 6Y674yhm7lAQtOZvHcNAg/0X9j+xBtfHtmBsf/S3nuQtXc30w/9hAkzChBfl2OW0CTNno40/FigIFq 
 P6TAfpwgx4PYQWgWmL8BQxTthfZBWWol0FH+TsgGRQ/nmZBgw/N2749Peuw+dGgJvkqso+fUVZnmJe 
 y0W39NdGO2DKl2FuxLUn2zwLVs9ko1UHyUR0pJxSBmD8/pYS7mZDgbh62b8g/rEB2bznLHnTfb1s1A 
 tMumQ4sINkgjywjjc5PlQBfX/DC35HgeetZS2tk9XuHAFJOPwtHRgQZ1NJx+mg/IFibu6eOrc0nnXY 
 +jDGtvIIH4NAyCtqMoEokw0WJlgLjLXEYFdjv4EiZ8mxvmGsBuOU6V8yOABtTblBauQ9CewGuIkQDU 
 s910tfX8RsWVCR1J4CYw9D15X6FYaAAfNxlNXh9m9nYEl/IBv+C+U45e5sjEwsSaii/6V1vawxfD0b 
 Dz6xOzFQTQF0jFXREblN9tR+tjhcITl0JwQkG86xByCpPih9GYqhdDZraLQCLiGRAufXdwWFNyaRei 
 S24akYqrPjF5S+OcP5B9lKJVKlGf7d8SusVNjVcKMGWqVDPp8WdzS7RyvgkGPkp+gyp64uC1bFOY3l 
 DDsU4YKlDoQWC+wwlq1FLuUJKUMmaph29owVQ8BXS1dkvUUsBSGGdBYcZSHw1YzFTVgyEcEqnZj906 
 9NGGGViODsge0xcSBBH8Hz1Q0eJITVDxCtDOIPVRnOxiZXT9+YTk1rLSaKJtmoEBFGk/LxyFgAbvdS 
 p62nnt84PkS85hsaPnq6Z+7tvGrc/R0uNmVp5pdxDvVgnala7RzJlIFgcLWRVbqEUNRa72oIkH1p/R 
 l9oI9F4elcJUzOqqlref0Y/tsQHrNwImssd70C9OXRJlYLuzTePZAx0b5FjIvreJgw41aKciPoTJtc 
 ApPznRXwmAwTRT2tYjYhhyYOiABn4imK839+Uip01cRMgOzxDsBzRsdqLEhbXNCXzikGgy7F5nq1Et 
 G8t2UT8fZKBM/mBFbRoeooNLcGppWNqP5U6inJoJhkqmA6FJNn0Z+K01cW8/cQ2Eu7mI6vmInYFG30 
 xC0wpA5hQcSsChd27ionlTaQRMh8nvCeWi/soBUtk5/sMYHTktfnAUvMDslg1fMMWsmwSVxnodA7lZ 
 0khT9/0DnoZakQtz1HHYr/PzWo7ijhyitjDjaeKWNSLVyPR2dio9VlXqVSte8QE9r9BaUxgII93wxn 
 Y6B6l1SwpdZPr9csvcdMMkFKhR2e/ZDVEDs9t4c/Xxy6iSZGPfPpnNbLcgP+H6GMuURzvHTYta/ttR 
 +/NDOKcFPQAJr7zu/njq/nlnZMmFQ/AJZnU+TS9ndStVlJIo/2TFP7DMUs9/eT9pPk/azWOmQMRRbu 
 +R5+1P0ijMxS4LAqC8ZiYnxb4B4kztSkMA1uh4tLlSGdni8nBh7qmiR9y9tm5Esaz81wbJ0W6WxsDf 
 4LsUpNj1yvFQl+I7E3v2bPBBNHMtR2YPqu9Qk2peKx+drD9xMBQFvnKAnDrfVGZV9cfSbKm8cU8Dxx 
 1nvM4f7QbsTyJXzfcLbV+m+QpfUdvPbnLbHNoMFYjqpjgu8yvlHFqHsrmOg6nj+cF+uwDp6kdnjSxk 
 yqprU4PxOIK3MEKgEw6S+T3+f0t9nCNWkDouCv56jMy8826dnT+jXPv19is/iEObLJDGQSiCMCoZvS 
 nSJ/YoSohK8mFIyl07X8lJp7zbsFBOkM9N0i9xgfbpb5/k6MTqQ0HouKJTCOcG7WGzlX6NZnSGYmOY 
 9rtOJ30zVKegztAD/amcUftEyL1oe76ia4bh/WKWP7ZzpFvpY+wzr8XSTMzVCusamdltpN65qllAS3 
 WKwYKPVtSOGqkcUNtR2D2BUjL0kWwA3hVG6/XqYAMaPtCEGXj6j3YE5SRzMRVJATceHxuMkldXXdqK 
 mVIJwkq/W4jh35VK7RLLR88XUIdBIUcc7i5WVMPYiM6UTITaCFwYn9TfthkHEwTo6M2vuWzYj4KWmu 
 hd37fph2FWMO0Y4aoQbMcJEi/AZlLT0xMSNMLy9O5d1fL1V4eXJ259fvzt+FeDs3DbLXN2KVkpjDoV 
 oCNTH64IAe+gXW80c/h8/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/P 
 j8+Pz4/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/Pj8+Pz4/PvD5fwCMM96NAIgEAA=="""         
                                                                                
 archive = Path("submission.tar.gz")                                            
 archive.write_bytes(base64.b64decode(ARCHIVE_B64))                             
 assert hashlib.sha256(archive.read_bytes()).hexdigest() ==                     
 EXPECTED_ARCHIVE_SHA256                                                        
 with tarfile.open(archive, "r:gz") as tf:                                      
     assert tf.getnames() == EXPECTED_MEMBERS                                   
     main_bytes = tf.extractfile("main.py").read()                              
 assert hashlib.sha256(main_bytes).hexdigest() == EXPECTED_MAIN_SHA256          
 Path("main.py").write_bytes(main_bytes)                                        
 py_compile.compile("main.py", doraise=True)                                    
 print("runtime: main.py")                                                      
 print("main.py SHA-256:", EXPECTED_MAIN_SHA256)                                
 print("archive SHA-256:", EXPECTED_ARCHIVE_SHA256)                             
                                                                                

--------------------------------------------------------------------------------

Import boundary                                                                 


--------------------------------------------------------------------------------

                                                                                
 from importlib.util import module_from_spec, spec_from_file_location           
 from pathlib import Path                                                       
 import hashlib, sys                                                            
                                                                                
 spec = spec_from_file_location("submission_agent", "main.py")                  
 submission_agent = module_from_spec(spec)                                      
 sys.modules[spec.name] = submission_agent                                      
 spec.loader.exec_module(submission_agent)                                      
 assert callable(submission_agent.agent)                                        
 source = Path("main.py").read_text(encoding="utf-8")                           
 assert hashlib.sha256(Path("main.py").read_bytes()).hexdigest() ==             
 EXPECTED_MAIN_SHA256                                                           
 assert "if 288 <= step < 696:_R37_HORIZONS[player] = 4" in source              
 print("agent import: PASS")                                                    
 print("bounded sale horizon: 4")                                               
                                                                                

--------------------------------------------------------------------------------

5. Watch one exact 720-turn season                                              


--------------------------------------------------------------------------------

                                                                                
 from collections import Counter                                                
 from pathlib import Path                                                       
 import contextlib, io, math, base64                                            
 import numpy as np                                                             
 import pandas as pd                                                            
 import matplotlib.pyplot as plt                                                
 from IPython.display import HTML, Image, display                               
                                                                                
 with contextlib.redirect_stdout(io.StringIO()),                                
 contextlib.redirect_stderr(io.StringIO()):                                     
     from kaggle_environments import make                                       
                                                                                
 viz_env = make("kaggriculture", configuration={"episodeSteps": 720, "seed":    
 310031}, debug=False)                                                          
 with contextlib.redirect_stdout(io.StringIO()),                                
 contextlib.redirect_stderr(io.StringIO()):                                     
     viz_env.run([submission_agent.agent, submission_agent.agent])              
 assert len(viz_env.steps) == 720                                               
 assert int(viz_env.steps[-1][0].observation.step) == 719                       
 assert [str(s.status) for s in viz_env.steps[-1]] == ["DONE", "DONE"]          
                                                                                
 FOREST = "#173322"; MUTED = "#64776b"; GRID = "#d7e5dc"                        
 PALETTE = ["#2a8a54", "#168a9a", "#b78312", "#8b5fb2", "#c75b4f"]              
                                                                                
 def _show_table(frame, title, formats=None):                                   
     f = frame.copy()                                                           
     if formats:                                                                
         for col, func in formats.items():                                      
             if col in f.columns:                                               
                 f[col] = f[col].map(func)                                      
     h = f.to_html(index=False,                                                 
 escape=True).replace('class="dataframe"','class="forest-table"')               
     display(HTML(                                                              
         f'<div style="background:#fff!important;border:1px solid               
 #d5e3da;border-radius:17px;padding:14px 16px;overflow-x:auto;box-shadow:0 5px  
 16px rgba(24,68,44,.05);color:#173322!important;color-scheme:light">'          
         f'<div                                                                 
 style="font-size:11px;letter-spacing:.12em;text-transform:uppercase;font-weigh 
 t:800;color:#176b42;margin-bottom:9px">{title}</div>'                          
         '<style>.forest-table{border-collapse:collapse;width:100%;font-size:12 
 .8px;background:#fff!important;color:#203a2c!important;color-scheme:light}.for 
 est-table thead,.forest-table                                                  
 th{background:#edf5f0!important;color:#173322!important}.forest-table          
 th{padding:9px 10px;text-align:left;border-bottom:1px solid                    
 #d6e3da!important}.forest-table tbody,.forest-table tr,.forest-table           
 td{background:#fff!important;color:#203a2c!important}.forest-table tbody       
 tr:nth-child(even) td{background:#f7faf8!important}.forest-table tbody         
 tr:hover td{background:#edf7f1!important}.forest-table td{padding:9px          
 10px;border-bottom:1px solid #e5eee8!important}.forest-table tr:last-child     
 td{border-bottom:0!important}</style>'                                         
         + h + '</div>'                                                         
     ))                                                                         
                                                                                
 def _show_kpis(items, eyebrow="Executed season"):                              
     cards=[]                                                                   
     for label,value,note,accent in items:                                      
         cards.append(f'<div style="background:#fff;border:1px solid            
 #d5e3da;border-top:4px solid {accent};border-radius:16px;padding:13px          
 14px;color:#173322;box-shadow:0 4px 14px rgba(24,68,44,.04)"><div              
 style="font-size:10px;letter-spacing:.11em;text-transform:uppercase;font-weigh 
 t:800;color:#64786c">{label}</div><div                                         
 style="font-size:22px;font-weight:850;margin:3px 0 2px">{value}</div><div      
 style="font-size:12px;color:#687970">{note}</div></div>')                      
     display(HTML(f'<div                                                        
 style="font-size:11px;letter-spacing:.11em;text-transform:uppercase;font-weigh 
 t:800;color:#176b42;margin:16px 0 8px">{eyebrow}</div><div                     
 style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));g 
 ap:9px;margin-bottom:12px">'+''.join(cards)+'</div>'))                         
                                                                                
 def _forest_axes(ax, title, xlabel="", ylabel=""):                             
     ax.set_title(title, loc="left", color=FOREST, fontsize=12.5,               
 fontweight="bold", pad=10)                                                     
     ax.set_xlabel(xlabel, color=MUTED, fontsize=9); ax.set_ylabel(ylabel,      
 color=MUTED, fontsize=9)                                                       
     ax.tick_params(colors=MUTED, labelsize=8.2)                                
     ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False) 
     ax.spines["left"].set_color(GRID); ax.spines["bottom"].set_color(GRID)     
     ax.set_facecolor("#fbfdfb")                                                
                                                                                
 def _show_fig(fig, quality=70):                                                
     buf=io.BytesIO(); fig.savefig(buf, format="jpeg", dpi=92,                  
 bbox_inches="tight", facecolor="white", pil_kwargs={"quality": quality})       
     plt.close(fig)                                                             
     encoded=base64.b64encode(buf.getvalue()).decode("ascii")                   
     display(HTML(f'<img alt="Executed-season diagnostic chart"                 
 src="data:image/jpeg;base64,{encoded}"                                         
 style="display:block;max-width:100%;height:auto;margin:0                       
 auto;background:#fff">'))                                                      
                                                                                
 def _plant_count(farm):                                                        
     n=0                                                                        
     for row in farm.get("tiles", []):                                          
         for tile in row:                                                       
             if isinstance(tile, dict) and tile.get("kind") == "PLANT": n += 1  
     return n                                                                   
                                                                                
 def _pasture_count(farm):                                                      
     n=0                                                                        
     for row in farm.get("tiles", []):                                          
         for tile in row:                                                       
             if isinstance(tile, dict) and tile.get("kind") == "PASTURE": n +=  
 1                                                                              
     return n                                                                   
                                                                                
 def _tile_cat(tile):                                                           
     if tile == "LOCKED": return "LOCKED"                                       
     if tile is None: return "EMPTY"                                            
     if isinstance(tile, dict):                                                 
         if tile.get("kind") == "PLANT": return tile.get("crop", "PLANT")       
         return tile.get("kind", "OTHER")                                       
     return "OTHER"                                                             
                                                                                
 def show_motion(env, seat=0, stride=12, duration=18):                          
     frame_ids=list(range(0,len(env.steps),stride))                             
     if frame_ids[-1] != len(env.steps)-1: frame_ids.append(len(env.steps)-1)   
     obs=[env.steps[i][seat].observation for i in frame_ids]                    
     pid=int(obs[0].player); farms=[o.farms[pid] for o in obs]                  
     rows=len(farms[0]["tiles"]); cols=len(farms[0]["tiles"][0]); cell=24;      
 gap=2; x0=32; y0=67                                                            
     colors={"LOCKED":"#263b31","EMPTY":"#e9f0eb","WHEAT":"#e5b94e","CARROT":"# 
 e99a4a","TOMATO":"#d96b5f","STRAWBERRY":"#d85c70","MELON":"#61b873","PASTURE": 
 "#4b9da5","WEED":"#a66bb5","COOP":"#9b795e","OTHER":"#a9b8af"}                 
     p=['<div style="background:#fff;border:1px solid                           
 #d5e3da;border-radius:22px;padding:12px;margin:14px 0;box-shadow:0 8px 24px    
 rgba(24,68,44,.06);overflow-x:auto;color:#173322"><svg viewBox="0 0 930 365"   
 width="100%"                                                                   
 style="min-width:730px;max-width:1000px;display:block;margin:auto"             
 xmlns="http://www.w3.org/2000/svg">']                                          
     p+=['<rect x="8" y="8" width="914" height="349" rx="21" fill="#f8fbf9"     
 stroke="#d6e2da"/><text x="30" y="34" font-size="17" font-weight="800"         
 fill="#173322">Executed farm in motion</text><text x="30" y="52"               
 font-size="11" fill="#607168">Compressed from the exact 720-turn self-play     
 trajectory · single-file controller · sale horizon 4</text>']                  
     # progress rail                                                            
     p.append('<line x1="530" y1="36" x2="870" y2="36" stroke="#d1ddd5"         
 stroke-width="7" stroke-linecap="round"/>')                                    
     p.append(f'<circle cx="530" cy="36" r="7" fill="#fff" stroke="#173322"     
 stroke-width="2"><animate attributeName="cx" values="530;870"                  
 dur="{duration}s" repeatCount="indefinite"/></circle>')                        
     p.append('<text x="530" y="56" font-size="9"                               
 fill="#607168">start</text><text x="852" y="56" font-size="9"                  
 fill="#607168">close</text>')                                                  
     # tiles                                                                    
     for r in range(rows):                                                      
         for c in range(cols):                                                  
             vals=[colors.get(_tile_cat(f["tiles"][r][c]),colors["OTHER"]) for  
 f in farms]                                                                    
             x=x0+c*cell; y=y0+r*cell                                           
             p.append(f'<rect x="{x}" y="{y}" width="{cell-gap}"                
 height="{cell-gap}" rx="4" fill="{vals[0]}"><animate attributeName="fill"      
 values="{";".join(vals)}" dur="{duration}s" calcMode="discrete"                
 repeatCount="indefinite"/></rect>')                                            
     # farmer                                                                   
     xs=[]; ys=[]                                                               
     for f in farms:                                                            
         rr,cc=f["farmer"]; xs.append(x0+cc*cell+(cell-gap)/2);                 
 ys.append(y0+rr*cell+(cell-gap)/2)                                             
     p.append(f'<circle cx="{xs[0]:.1f}" cy="{ys[0]:.1f}" r="7.5" fill="#fff"   
 stroke="#173322" stroke-width="2.5"><animate attributeName="cx"                
 values="{";".join(f"{v:.1f}" for v in xs)}" dur="{duration}s"                  
 repeatCount="indefinite"/><animate attributeName="cy"                          
 values="{";".join(f"{v:.1f}" for v in ys)}" dur="{duration}s"                  
 repeatCount="indefinite"/></circle>')                                          
     # right readout                                                            
     p.append('<text x="310" y="86" font-size="10" font-weight="800"            
 letter-spacing="1.2" fill="#607168">HOW TO READ THIS</text>')                  
     notes=[("Fields appear","productive tiles replace empty ground"),("Parent  
 policy stays coherent","the white marker follows the executed                  
 controller"),("Reservation stays local","only already-planned sales move       
 earlier"),("Sales stay bounded","lookahead stops within four own actions and   
 the current shop block")]                                                      
     yy=108                                                                     
     for a,b in notes:                                                          
         p.append(f'<circle cx="314" cy="{yy-3}" r="4" fill="#2a8a54"/><text    
 x="327" y="{yy}" font-size="12" font-weight="800"                              
 fill="#173322">{a}</text><text x="327" y="{yy+17}" font-size="10.5"            
 fill="#607168">{b}</text>'); yy+=48                                            
     p.append('<text x="310" y="310" font-size="9.5" fill="#607168">Tile colors 
 are descriptive only; the animation does not drive the agent.</text>')         
     p.append('</svg></div>'); display(HTML(''.join(p)))                        
                                                                                
 # Build daily summaries from seat 0 only.                                      
 days=np.arange(1,31)                                                           
 daily_farm_actions=[]; daily_market_orders=[]; daily_bank=[]; daily_hands=[];  
 daily_plants=[]; daily_pastures=[]                                             
 products=["WHEAT","STRAWBERRY","MILK","FERTILIZER"]                            
 daily_prices={p:[] for p in products}; mix=Counter()                           
 movement={"NORTH","SOUTH","EAST","WEST"};                                      
 crop={"PLANT","WATER","HARVEST","FERTILIZE","DIG"};                            
 livestock={"FEED","CARE","COLLECT_FERTILIZER"}                                 
 for d in range(30):                                                            
     a0=d*24; a1=min((d+1)*24,len(viz_env.steps))                               
     fops=0; mops=0                                                             
     for step in range(a0,a1):                                                  
         action=viz_env.steps[step][0].action or {}                             
         units=[action.get("farmer")] + list(action.get("hands",[]) or [])      
         for item in units:                                                     
             if not item: continue                                              
             op=item[0]                                                         
             if op=="PASS": mix["Pass"]+=1                                      
             else:                                                              
                 fops+=1                                                        
                 if op in movement: mix["Movement"]+=1                          
                 elif op in crop: mix["Crop work"]+=1                           
                 elif op in livestock: mix["Livestock"]+=1                      
                 elif op in {"PICKUP","DROP","PLACE"}: mix["Logistics"]+=1      
                 elif op.startswith("BUILD"): mix["Building"]+=1                
                 else: mix["Other farm"]+=1                                     
         orders=list(action.get("market",[]) or []); mops+=len(orders)          
         for order in orders:                                                   
             if not order: continue                                             
             if order[0]=="SELL": mix["Market sales"]+=1                        
             else: mix["Investment / buying"]+=1                                
     daily_farm_actions.append(fops); daily_market_orders.append(mops)          
     end=viz_env.steps[a1-1][0].observation; farm=end.farms[0]                  
     daily_bank.append(float(farm["money"]));                                   
 daily_hands.append(len(farm.get("hands",[])));                                 
 daily_plants.append(_plant_count(farm));                                       
 daily_pastures.append(_pasture_count(farm))                                    
     for pdt in products:                                                       
 daily_prices[pdt].append(float(end.market["prices"][pdt]))                     
                                                                                
 show_motion(viz_env)                                                           
 verification=pd.DataFrame([{"turns":len(viz_env.steps),"final                  
 step":int(viz_env.steps[-1][0].observation.step),"seat                         
 0":str(viz_env.steps[-1][0].status),"seat                                      
 1":str(viz_env.steps[-1][1].status),"main.py                                   
 SHA":hashlib.sha256(Path("main.py").read_bytes()).hexdigest()[:16]+"…"}])      
 _show_table(verification,"Exact-agent execution check")                        
                                                                                

--------------------------------------------------------------------------------

6. Evidence board — one executed season, four views                             


--------------------------------------------------------------------------------

                                                                                
 daily_total=np.array(daily_farm_actions)+np.array(daily_market_orders)         
 fig,axes=plt.subplots(2,2,figsize=(10.8,7.6))                                  
 ax=axes[0,0];                                                                  
 ax.plot(days,daily_total,linewidth=2.4,marker="o",markersize=3,color=PALETTE[0 
 ]); ax.fill_between(days,daily_total,alpha=.08,color=PALETTE[0]);              
 _forest_axes(ax,"1 · When activity peaked","Day","Observed actions");          
 ax.grid(axis="y",alpha=.20)                                                    
 ax=axes[0,1]                                                                   
 for pdt in products:                                                           
 ax.plot(days,daily_prices[pdt],linewidth=1.8,label=pdt.title())                
 _forest_axes(ax,"2 · What shared prices did","Day","Market price");            
 ax.legend(frameon=False,ncol=2,fontsize=7.8); ax.grid(axis="y",alpha=.18)      
 ax=axes[1,0]; ax.plot(days,daily_hands,linewidth=2,label="Hands");             
 ax.plot(days,daily_plants,linewidth=2,label="Plants");                         
 ax.plot(days,daily_pastures,linewidth=2,label="Pastures"); _forest_axes(ax,"3  
 · What the farm became","Day","Count");                                        
 ax.legend(frameon=False,ncol=3,fontsize=8); ax.grid(axis="y",alpha=.18)        
 ax=axes[1,1];                                                                  
 mf=pd.DataFrame(mix.items(),columns=["category","actions"]).sort_values("actio 
 ns"); ax.barh(mf["category"],mf["actions"],color=PALETTE[1],alpha=.88);        
 _forest_axes(ax,"4 · Where attention went","Actions","");                      
 ax.grid(axis="x",alpha=.18); ax.grid(axis="y",alpha=0)                         
 fig.suptitle("One executed season · workload, market, capacity,                
 attention",fontsize=16,fontweight="bold",color=FOREST,y=.995);                 
 fig.tight_layout(rect=[0.02,0.01,.99,.96],h_pad=2.4,w_pad=1.8); _show_fig(fig) 
 peak_idx=int(np.argmax(daily_total)); _show_kpis([("Peak activity",f"Day       
 {int(days[peak_idx])}",f"{int(daily_total[peak_idx])} observed                 
 actions",PALETTE[2]),("Final bank",f"{daily_bank[-1]:,.0f}","seat 0 in this    
 self-play run",PALETTE[0]),("Peak hands",str(int(max(daily_hands))),"labor     
 capacity",PALETTE[1]),("Peak plants",str(int(max(daily_plants))),"visible crop 
 footprint",PALETTE[3])])                                                       
                                                                                

--------------------------------------------------------------------------------

7. Three trends expose the timing                                               


--------------------------------------------------------------------------------

                                                                                
 fig,ax=plt.subplots(figsize=(10.6,4.4));                                       
 ax.plot(days,daily_farm_actions,linewidth=2.4,marker="o",markersize=3,label="F 
 arm actions",color=PALETTE[0]); _forest_axes(ax,"Workload · when was the       
 controller busiest?","Day","Farm actions"); ax.grid(axis="y",alpha=.2)         
 ax2=ax.twinx();                                                                
 ax2.plot(days,daily_market_orders,linewidth=2,marker="s",markersize=2.8,label= 
 "Market orders",color=PALETTE[1]); ax2.set_ylabel("Market                      
 orders",color=MUTED,fontsize=9); ax2.tick_params(colors=MUTED,labelsize=8);    
 ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(GRID)      
 h1,l1=ax.get_legend_handles_labels(); h2,l2=ax2.get_legend_handles_labels();   
 ax.legend(h1+h2,l1+l2,frameon=False,ncol=2,fontsize=8.5,loc="upper             
 center",bbox_to_anchor=(.5,-.14)); fig.subplots_adjust(bottom=.2);             
 _show_fig(fig)                                                                 
                                                                                

--------------------------------------------------------------------------------

                                                                                
 fig,ax=plt.subplots(figsize=(10.6,4.3))                                        
 for pdt in products:                                                           
 ax.plot(days,daily_prices[pdt],linewidth=2,label=pdt.title())                  
 _forest_axes(ax,"Market · how did the visible quotes evolve?","Day","Market    
 price"); ax.legend(frameon=False,ncol=4,fontsize=8.4,loc="upper left");        
 ax.grid(axis="y",alpha=.2); _show_fig(fig)                                     
                                                                                

--------------------------------------------------------------------------------

                                                                                
 fig,ax=plt.subplots(figsize=(10.6,4.4));                                       
 ax.plot(days,daily_hands,linewidth=2.1,label="Hands");                         
 ax.plot(days,daily_plants,linewidth=2.1,label="Plants");                       
 ax.plot(days,daily_pastures,linewidth=2.1,label="Pastures");                   
 _forest_axes(ax,"Capacity · what did the farm build and keep?","Day","Count"); 
 ax.legend(frameon=False,ncol=3,fontsize=8.5,loc="upper left");                 
 ax.grid(axis="y",alpha=.2)                                                     
 ax2=ax.twinx();                                                                
 ax2.plot(days,daily_bank,linewidth=2.0,color=PALETTE[2],alpha=.85,label="Bank" 
 ); ax2.set_ylabel("Bank",color=MUTED,fontsize=9);                              
 ax2.tick_params(colors=MUTED,labelsize=8);                                     
 ax2.spines["top"].set_visible(False); ax2.spines["right"].set_color(GRID);     
 _show_fig(fig)                                                                 
                                                                                

--------------------------------------------------------------------------------

8. Phase ledger — six-day operating windows                                     


--------------------------------------------------------------------------------

                                                                                
 windows=[("BLOCK 1",1,6),("BLOCK 2",7,12),("BLOCK 3",13,18),("BLOCK            
 4",19,24),("BLOCK 5",25,30)]                                                   
 rows=[]                                                                        
 for label,d0,d1 in windows:                                                    
     sl=slice(d0-1,d1)                                                          
     start_bank=daily_bank[d0-2] if d0>1 else                                   
 float(viz_env.steps[0][0].observation.farms[0]["money"])                       
     end_bank=daily_bank[d1-1]                                                  
     rows.append({"window":label,"days":f"{d0}–{d1}","bank                      
 Δ":end_bank-start_bank,"farm actions":int(sum(daily_farm_actions[sl])),"market 
 orders":int(sum(daily_market_orders[sl])),"peak                                
 hands":int(max(daily_hands[sl])),"peak plants":int(max(daily_plants[sl]))})    
 ledger=pd.DataFrame(rows); _show_table(ledger,"Six-day ledger · workload and   
 capacity",formats={"bank Δ":lambda x:f"{x:+,.0f}","farm actions":lambda        
 x:f"{x:,}","market orders":lambda x:f"{x:,}"})                                 
 x=np.arange(len(ledger)); w=.36; fig,ax=plt.subplots(figsize=(10.6,4.2));      
 ax.bar(x-w/2,ledger["farm actions"],w,label="Farm actions",alpha=.9);          
 ax.bar(x+w/2,ledger["market orders"],w,label="Market orders",alpha=.78);       
 _forest_axes(ax,"Workload by six-day window · diagnostic view","Season         
 window","Observed actions"); ax.set_xticks(x,ledger["window"]);                
 ax.legend(frameon=False,ncol=2,loc="upper right",fontsize=8.5);                
 ax.grid(axis="y",alpha=.2); ax.grid(axis="x",alpha=0); _show_fig(fig)          
                                                                                

--------------------------------------------------------------------------------

9. Inside one turn: parent action first, bounded sale timing around it          


--------------------------------------------------------------------------------

10. What remains deliberately simple                                            


--------------------------------------------------------------------------------

11. Submission boundary                                                         


--------------------------------------------------------------------------------

                                                                                
 import hashlib, tarfile                                                        
 from pathlib import Path                                                       
                                                                                
 with tarfile.open(archive, "r:gz") as tf:                                      
     members = tf.getnames()                                                    
     assert members == EXPECTED_MEMBERS                                         
     archived = tf.extractfile("main.py").read()                                
     assert archived == Path("main.py").read_bytes()                            
     assert hashlib.sha256(archived).hexdigest() == EXPECTED_MAIN_SHA256        
 assert hashlib.sha256(archive.read_bytes()).hexdigest() ==                     
 EXPECTED_ARCHIVE_SHA256                                                        
 print("variant:", VARIANT)                                                     
 print("files:", ", ".join(members))                                            
 print("internet required: NO")                                                 
 print("external Dataset required: NO")                                         
 print("archive SHA-256:", EXPECTED_ARCHIVE_SHA256)                             
 print("archive byte check: PASS")                                              
                                                                                

--------------------------------------------------------------------------------

Takeaways                                                                       

