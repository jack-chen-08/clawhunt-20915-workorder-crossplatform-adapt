/* 取数封装：客户端只带 X-Client-Platform 头，不把它塞进查询串。 */
(function (root) {
  function requestJson(url, platform) {
    return fetch(url, { headers: { "X-Client-Platform": String(platform || "") } }).then(function (resp) {
      return resp.text().then(function (text) {
        var body = null;
        try {
          body = text ? JSON.parse(text) : null;
        } catch (err) {
          body = { error: { code: "E_BAD_BODY", message: "response is not json" } };
        }
        return { status: resp.status, ok: resp.ok, body: body, etag: resp.headers.get("etag") };
      });
    });
  }

  root.DeskApi = { requestJson: requestJson };
})(window);
