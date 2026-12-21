package org.bpm.utils.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;

@Data
@JsonIgnoreProperties(ignoreUnknown = true)
public class ProcessDefinitionDiagramDto {
    /** The BPMN 2.0 XML. */
    private String bpmn20Xml;
}
