HOOK_SCRIPT = """
var libcrypto = null;
var hooked = false;

// 嘗試找到OpenSSL庫的多個可能名稱
var possibleNames = [
    "libcrypto-1_1.dll",
    "libcrypto-1_1-x64.dll", 
    "libcrypto-3.dll",
    "libcrypto-3-x64.dll",
    "libeay32.dll",
    "ssleay32.dll"
];

for (var i = 0; i < possibleNames.length; i++) {
    try {
        libcrypto = Process.getModuleByName(possibleNames[i]);
        // console.log("找到OpenSSL庫: " + libcrypto.name);
        break;
    } catch(e) {
        // 繼續嘗試下一個
    }
}

if (!libcrypto) {
    // 嘗試枚舉所有模組找包含crypto的
    Process.enumerateModules().forEach(function(module) {
        if (module.name.toLowerCase().includes('crypto') || 
            module.name.toLowerCase().includes('ssl')) {
            console.log("可能的加密庫: " + module.name);
        }
    });
    console.log("無法找到OpenSSL庫，請檢查LINE是否使用OpenSSL");
} else {
    // Hook EVP_DecryptUpdate
    var hookDecryptUpdate = function() {
        try {
            var EVP_DecryptUpdate = libcrypto.getExportByName("EVP_DecryptUpdate");
            if (EVP_DecryptUpdate) {
                Interceptor.attach(EVP_DecryptUpdate, {
                    onEnter: function(args) {
                        this.startTime = Date.now()
                        this.ctx = args[0];
                        this.out = args[1];
                        this.outl = args[2];
                        this.inp = args[3];
                        this.inl = args[4];
                    },
                    onLeave: function(retval) {
                        try {
                            if (retval && retval.toInt32() == 1) {  // 成功
                                var outlen = this.outl.readU32();
                                if (outlen > 100 && outlen < 2*1024*1024) {  // 2MB限制
                                    var data = this.out.readByteArray(outlen);
                                    
                                    // 搜尋附近記憶體中的OID
                                    var oid = null;
                                    for (var offset = -0x300; offset <= 0x300; offset += 0x20) {
                                        try {
                                            var searchAddr = this.out.add(offset);
                                            var searchData = searchAddr.readUtf8String(64);
                                            if (searchData) {
                                                var match = searchData.match(/cj[0-9a-z]+/);
                                                if (match) {
                                                    oid = match[0];
                                                    break;
                                                }
                                            }
                                        } catch(e) {
                                            // 忽略讀取錯誤
                                        }
                                    }
                                    
                                    // 檢查是否為JPEG數據
                                    var firstBytes = new Uint8Array(data.slice(0, 4));
                                    if (firstBytes[0] == 0xFF && firstBytes[1] == 0xD8) {
                                        send({
                                            type: "decrypted_jpeg",
                                            data: Array.from(new Uint8Array(data)),
                                            oid: oid || "unknown",
                                            address: this.out.toString(),
                                            size: outlen,
                                            timestamp: this.startTime
                                        });
                                    }
                                }
                            }
                        } catch(e) {
                            console.log("DecryptUpdate處理錯誤: " + e.message);
                        }
                    }
                });
                console.log("已Hook EVP_DecryptUpdate");
                hooked = true;
            }
        } catch(e) {
            console.log("Hook EVP_DecryptUpdate失敗: " + e.message);
        }
    };
    
    // Hook EVP_CipherFinal_ex
    var hookCipherFinal = function() {
        try {
            var EVP_CipherFinal_ex = libcrypto.getExportByName("EVP_CipherFinal_ex");
            if (EVP_CipherFinal_ex) {
                Interceptor.attach(EVP_CipherFinal_ex, {
                    onEnter: function(args) {
                        this.startTime = Date.now();
                        this.ctx = args[0];
                        this.out = args[1];  
                        this.outl = args[2];
                    },
                    onLeave: function(retval) {
                        try {
                            if (retval && retval.toInt32() == 1) {
                                var outlen = this.outl.readU32();
                                if (outlen > 10 && outlen < 1024*1024) {
                                    // CipherFinal通常是最後的數據片段，不太可能是完整JPEG
                                    // 但我們記錄它以備分析
                                    send({
                                        type: "cipher_final",
                                        size: outlen,
                                        address: this.out.toString(),
                                        timestamp: this.startTime
                                    });
                                }
                            }
                        } catch(e) {
                            console.log("CipherFinal處理錯誤: " + e.message);
                        }
                    }
                });
                console.log("已Hook EVP_CipherFinal_ex");
                hooked = true;
            }
        } catch(e) {
            console.log("Hook EVP_CipherFinal_ex失敗: " + e.message);
        }
    };
    
    // 執行Hook
    hookDecryptUpdate();
    hookCipherFinal();
    
    if (!hooked) {
        console.log("未能成功Hook任何函數");
    }
}
"""