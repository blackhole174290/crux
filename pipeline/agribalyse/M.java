import java.nio.file.*;
import java.sql.*;
import java.util.*;

/** 複数のクエリを1回の起動で実行する。引数：DBパス、クエリファイル、出力ディレクトリ。
 *  クエリファイルは "### 名前" の行で区切る。結果は 出力ディレクトリ/名前.tsv に書く。 */
public class M {
  public static void main(String[] a) throws Exception {
    Connection c = DriverManager.getConnection("jdbc:derby:" + a[0]);
    String text = Files.readString(Path.of(a[1]));
    for (String block : text.split("(?m)^### ")) {
      if (block.isBlank()) continue;
      int nl = block.indexOf('\n');
      String name = block.substring(0, nl).trim(), sql = block.substring(nl + 1).trim();
      StringBuilder out = new StringBuilder();
      try (Statement s = c.createStatement(); ResultSet r = s.executeQuery(sql)) {
        ResultSetMetaData m = r.getMetaData(); int n = m.getColumnCount();
        for (int i = 1; i <= n; i++) out.append(i > 1 ? "\t" : "").append(m.getColumnLabel(i));
        out.append('\n');
        while (r.next()) {
          for (int i = 1; i <= n; i++) {
            String v = r.getString(i);
            out.append(i > 1 ? "\t" : "").append(v == null ? "" : v.replace('\t', ' ').replace('\n', ' '));
          }
          out.append('\n');
        }
      }
      Files.writeString(Path.of(a[2], name + ".tsv"), out.toString());
      System.out.println(name + ": done");
    }
  }
}
