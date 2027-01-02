package processor

import (
    "encoding/json"
    "os"
    "strconv"
    "testing"
)

// Use ordinary scc formatters on a fixed stream, with no change to the implementation.
func TestJVMReference(t *testing.T) {
    var sets [][]FileJob
    data, err := os.ReadFile("/tmp/sets.json")
    if err != nil { t.Fatal(err) }
    if err = json.Unmarshal(data, &sets); err != nil { t.Fatal(err) }
    SortBy = "name"
    for i, rows := range sets {
        stream := func() chan *FileJob {
            ch := make(chan *FileJob, len(rows))
            for j := range rows { ch <- &rows[j] }
            close(ch)
            return ch
        }
        dst := "/tmp/ref/" + strconv.Itoa(i)
        if err := os.WriteFile(dst+".csv", []byte(toCSVFiles(stream())), 0600); err != nil { t.Fatal(err) }
        out, err := os.Create(dst+".stream")
        if err != nil { t.Fatal(err) }
        original := os.Stdout
        os.Stdout = out
        toCSVStream(stream())
        os.Stdout = original
        if err := out.Close(); err != nil { t.Fatal(err) }
    }
}
