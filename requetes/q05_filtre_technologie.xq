xquery version "3.1";
(: 10. Offres qui demandent une technologie choisie parmi une liste d'options.
       Correspondance exacte sur un élément de la liste "A ; B ; C". :)
declare copy-namespaces no-preserve, inherit;
declare variable $src as xs:string external := "../xml_xsd_xsl/offres.xml";
declare variable $tech as xs:string external := "LangGraph";

<resultats tech="{$tech}">{
  doc($src)//offre[some $t in tokenize(Technologies_et_outils, ";")
                   satisfies normalize-space($t) = $tech]
}</resultats>
