// WebKit 이 JSON 을 실제로 컴파일하는지 확인합니다. 사용: compile_check <json 경로>...
import WebKit
import Foundation
let paths = Array(CommandLine.arguments.dropFirst())
DispatchQueue.main.async {
    var pending = paths.count
    for p in paths {
        let json = try! String(contentsOfFile: p, encoding: .utf8)
        let t0 = Date()
        WKContentRuleListStore.default().compileContentRuleList(forIdentifier: "chk-\(UUID().uuidString)", encodedContentRuleList: json) { list, err in
            let dt = Date().timeIntervalSince(t0)
            print("\((p as NSString).lastPathComponent): \(list != nil ? "컴파일 성공" : "실패 \(err.map{String(describing:$0)} ?? "")") \(String(format:"%.1f", dt))초")
            pending -= 1
            if pending == 0 { exit(0) }
        }
    }
}
RunLoop.main.run()
