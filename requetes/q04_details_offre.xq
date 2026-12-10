xquery version "3.1";
(: 9. Toutes les informations sur une offre spécifique (par identifiant). :)
declare copy-namespaces no-preserve, inherit;
declare variable $src as xs:string external := "../xml_xsd_xsl/offres.xml";
declare variable $id as xs:string external := "O21";

<resultats>{ doc($src)//offre[@id = $id] }</resultats>
