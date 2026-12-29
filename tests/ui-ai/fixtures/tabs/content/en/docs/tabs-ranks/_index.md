---
title: Tabs ranks
---

Press {{< kbd Ctrl K >}} first so the tabs below do not start at ordinal 0.

{{< tabs group="lang" >}}
{{< tab label="Java" value="java" >}}first java{{< /tab >}}
{{< tab label="Go" value="go" >}}first go{{< /tab >}}
{{< /tabs >}}

```text
{{</* tabs group="lang" */>}} is escaped and never runs, but Hugo runs {{< kbd Esc >}} here.
```

<!-- Hugo also runs {{< kbd Tab >}} inside an HTML comment. -->

{{< tabs group="other" >}}
{{< tab label="One" value="one" >}}other one{{< /tab >}}
{{< /tabs >}}

{{< tabs group="lang" >}}
{{< tab label="Java" value="java" >}}
second java

{{< tabs group="lang" >}}
{{< tab label="Java" value="java" >}}nested java{{< /tab >}}
{{< /tabs >}}
{{< /tab >}}
{{< /tabs >}}

{{< tabs >}}
{{< tab label="Plain" >}}ungrouped{{< /tab >}}
{{< /tabs >}}

{{% steps %}}

### Inside steps

{{< tabs group="lang" >}}
{{< tab label="Java" value="java" >}}stepped java{{< /tab >}}
{{< /tabs >}}

{{% /steps %}}

A quoted label may contain `key=value` text that is not an argument.

{{< tabs label="Choose group=foo here" group="lang" >}}
{{< tab label="Pick value=zzz" value="java" >}}quoted java{{< /tab >}}
{{< /tabs >}}

{{< tabs label="Example >}} text" group="lang" >}}
{{< tab label="Say %}} here" value="java" >}}quoted delimiter{{< /tab >}}
{{< /tabs >}}

{{< tabs label=`Raw %}} text` group="lang" >}}
{{< tab label=`Raw >}} text` value="java" >}}raw delimiter{{< /tab >}}
{{< /tabs >}}
